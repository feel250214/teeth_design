import json
import sys

import numpy as np
import pyvista as pv
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QFileDialog,
                             QMessageBox, QComboBox, QLineEdit)
from pyvistaqt import QtInteractor


class DentalApplianceDesigner(QMainWindow):
    def __init__(self):
        super().__init__()
        # 初始化变量，还得加到初始化函数里
        self.plane_points = []
        self.plane_point_names = []
        self.json_open = False
        self.plane_center = None  # 表示平面中心点
        self.plane_normal = None  # 表示平面法向量
        self.teeth_mesh = None
        self.wire_path = []
        self.control_points = []
        self.current_point_index = -1
        self.point_actors = []
        self.move_mode = False
        self.dragging = False
        self.selected_point_index = None
        self.temp_point_actor = None
        self.temp_point_position = None
        self.teeth_model_path = None  # 记录模型路径

        # 在初始化部分添加
        self.free_draw_mode = False
        self.selected_free_point = None  # 当前选中的自由绘制点索引

        # 自由绘制历史栈
        self.free_draw_history = []

        self.setWindowTitle("牙科保持器辅助设计软件")
        self.setGeometry(100, 100, 1200, 800)
        # 创建主窗口部件和布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # 创建3D可视化区域
        self.plotter = QtInteractor(central_widget)
        main_layout.addWidget(self.plotter, 3)

        # 创建控制面板
        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)
        control_layout.setAlignment(Qt.AlignTop)
        main_layout.addWidget(control_panel, 1)

        self.keyboard_event()

        # 添加控制按钮和选项
        load_btn = QPushButton("加载牙齿模型")
        load_btn.clicked.connect(self.load_teeth_model)
        control_layout.addWidget(load_btn)
        self.input_json_btn = QPushButton("从JSON导入文件与锚点")
        self.input_json_btn.clicked.connect(self.func_input_pt)
        control_layout.addWidget(self.input_json_btn)

        # 路径生成选项
        path_gen_label = QLabel("路径生成选项:")
        control_layout.addWidget(path_gen_label)
        self.set_plane_btn = QPushButton("设置剖面")
        self.set_plane_btn.clicked.connect(self.set_plane)
        self.set_plane_btn.setEnabled(False)
        control_layout.addWidget(self.set_plane_btn)
        self.confirm_plane_btn = QPushButton("确认剖面")
        self.confirm_plane_btn.clicked.connect(self.confirm_plane)
        self.confirm_plane_btn.setEnabled(False)
        control_layout.addWidget(self.confirm_plane_btn)
        self.choose_tooth_btn = QPushButton("手动点选尖牙")
        self.choose_tooth_btn.clicked.connect(self.choose_tooth)
        self.choose_tooth_btn.setEnabled(False)
        control_layout.addWidget(self.choose_tooth_btn)
        self.draw_teeth_line_btn = QPushButton("绘制前牙唇弓弯折线（请先更新参数）")
        self.draw_teeth_line_btn.clicked.connect(self.draw_teeth_line)
        self.draw_teeth_line_btn.setEnabled(False)
        control_layout.addWidget(self.draw_teeth_line_btn)
        self.draw_teeth_U_btn = QPushButton("绘制 U 型曲（请先更新参数）")
        self.draw_teeth_U_btn.clicked.connect(self.draw_teeth_U)
        self.draw_teeth_U_btn.setEnabled(False)
        control_layout.addWidget(self.draw_teeth_U_btn)
        self.delete_u_curve_btn = QPushButton("删除上一个U型曲")
        self.delete_u_curve_btn.clicked.connect(self.delete_u_curve)
        self.delete_u_curve_btn.setEnabled(True)
        control_layout.addWidget(self.delete_u_curve_btn)

        # 在控制面板添加自由绘制按钮
        self.free_draw_btn = QPushButton("自由绘制")
        self.free_draw_btn.clicked.connect(self.toggle_free_draw_mode)
        self.free_draw_btn.setEnabled(False)  # 初始状态为禁用
        control_layout.addWidget(self.free_draw_btn)

        # 在控制面板添加撤销按钮
        self.undo_free_draw_btn = QPushButton("撤销自由绘制")
        self.undo_free_draw_btn.clicked.connect(self.undo_free_draw)
        self.undo_free_draw_btn.setEnabled(False)
        control_layout.addWidget(self.undo_free_draw_btn)

        self.save_json_btn = QPushButton("保存设计为JSON")
        self.save_json_btn.clicked.connect(self.save_design_as_json)
        self.save_json_btn.setEnabled(False)
        control_layout.addWidget(self.save_json_btn)

        self.u_dir_combo = QComboBox()
        self.u_dir_combo.addItems(["向下", "向上"])
        control_layout.addWidget(QLabel("U型曲方向:"))
        control_layout.addWidget(self.u_dir_combo)

        u_control_label = QLabel("参数控制:")
        control_layout.addWidget(u_control_label)

        u_height_layout = QHBoxLayout()
        u_height_label = QLabel("高度:")
        u_height_layout.addWidget(u_height_label)
        self.u_height_input = QLineEdit("5.0")

        u_height_layout.addWidget(self.u_height_input)
        control_layout.addLayout(u_height_layout)
        u_width_layout = QHBoxLayout()
        u_width_label = QLabel("宽度比例:")
        u_width_layout.addWidget(u_width_label)
        self.u_width_input = QLineEdit("0.35")
        u_width_layout.addWidget(self.u_width_input)
        control_layout.addLayout(u_width_layout)
        radius_layout = QHBoxLayout()
        radius_label = QLabel("前牙唇弓宽度:")
        radius_layout.addWidget(radius_label)
        self.radius_input = QLineEdit("0.3")
        radius_layout.addWidget(self.radius_input)
        control_layout.addLayout(radius_layout)

        distance_layout = QHBoxLayout()
        distance_label = QLabel("与牙龈距离:")
        distance_layout.addWidget(distance_label)
        self.distance_input = QLineEdit("5.0")
        distance_layout.addWidget(self.distance_input)
        control_layout.addLayout(distance_layout)

        self.update_u_params_btn = QPushButton("更新参数")
        self.update_u_params_btn.clicked.connect(self.update_u_params)
        control_layout.addWidget(self.update_u_params_btn)
        # 状态栏
        self.statusBar().showMessage("就绪")

        # 设置初始背景
        self.plotter.set_background("white")

    def keyboard_event(self):
        """键盘按键绑定"""
        # 绑定键盘 D 键清空
        self.plotter.add_key_event("d", self.clear_pick_points)

        # 绑定键盘 M 键进入移动点模式
        self.plotter.add_key_event("m", self.toggle_move_mode)

    def initialization(self):
        """
        初始化
        :return:
        """
        if self.teeth_mesh is not None:
            self.plane_points = []
            self.plane_point_names = []
            self.json_open = False
            self.plane_center = None  # 表示平面中心点
            self.plane_normal = None  # 表示平面法向量
            self.plotter.clear()  # 清除3D视图中的所有内容
            self.control_points = []
            self.point_actors = []
            self.wire_path = []
            self.current_point_index = -1
            self.move_mode = False
            self.dragging = False
            self.selected_point_index = None
            if self.temp_point_actor:
                self.plotter.remove_actor(self.temp_point_actor)
                self.temp_point_actor = None
            # 禁用相关按钮
            self.choose_tooth_btn.setEnabled(False)
            self.draw_teeth_line_btn.setEnabled(False)
            self.input_json_btn.setEnabled(False)
            self.free_draw_btn.setEnabled(False)  # 禁用自由绘制按钮

    def load_teeth_model(self):
        """
        加载牙齿STL模型
        :return:
        """
        if not self.json_open:
            file_path, _ = QFileDialog.getOpenFileName(
                self, "打开牙齿模型", "", "STL文件 (*.stl)"
            )
            if self.teeth_model_path is not None:
                self.initialization()
            try:
                self.teeth_model_path = file_path  # 记录模型路径
                self.load_model(self.teeth_model_path)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载模型时出错: {str(e)}")

        else:
            self.json_open = False
            if self.teeth_model_path is not None:
                self.initialization()
            try:
                self.load_model(self.teeth_model_path)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"加载模型时出错: {str(e)}")

    def load_model(self, file_path):
        # 清除现有的可视化内容
        self.plotter.clear()
        # 使用PyVista加载STL文件
        self.teeth_mesh = pv.read(file_path)
        # 添加网格到绘图器
        self.plotter.add_mesh(self.teeth_mesh, color="white", show_edges=True, point_size=10,
                              render_points_as_spheres=True)
        # 调整相机位置
        self.plotter.view_isometric()
        self.plotter.reset_camera()
        # 启用控制按钮
        self.set_plane_btn.setEnabled(True)
        self.save_json_btn.setEnabled(True)

        self.statusBar().showMessage(f"已加载模型: {file_path}")

    def set_plane(self):
        """
        选择三个点，定义一个平面，并显示出来
        """
        self.confirm_plane_btn.setEnabled(True)
        if self.teeth_mesh is None:
            self.statusBar().showMessage("请先加载牙齿模型")
            return

        # 禁用自由绘制按钮
        self.free_draw_btn.setEnabled(False)

        self.statusBar().showMessage("请依次选择3个点定义平面")

        def pick_callback(point):
            if len(self.plane_points) >= 3:
                self.statusBar().showMessage("已经选择了3个点，按D清空后才能重新设置")
                return

            self.plane_points.append(point)
            sphere = pv.Sphere(radius=0.3, center=point)
            name = f"plane_point_{len(self.plane_points)}"
            self.plotter.add_mesh(sphere, name=name, color="red", reset_camera=False)
            self.plane_point_names.append(name)
            self.plotter.render()

            if len(self.plane_points) == 3:
                self.update_plane()

        self.plotter.disable_picking()
        # 开启点拾取模式
        self.plotter.enable_surface_point_picking(
            callback=pick_callback,
            left_clicking=False,
            show_message=True
        )

    def update_plane(self):
        """根据3个点更新平面"""
        p1, p2, p3 = [np.array(p) for p in self.plane_points]
        v1 = p2 - p1
        v2 = p3 - p1
        normal = np.cross(v1, v2)
        normal = normal / np.linalg.norm(normal)
        center = (p1 + p2 + p3) / 3.0

        self.plane_normal = normal
        self.plane_center = center

        # 如果之前有平面，删除
        self.plotter.remove_actor("plane")

        plane = pv.Plane(center=center, direction=normal, i_size=100, j_size=100)
        self.plotter.add_mesh(plane, name="plane", color="yellow", style="surface", opacity=0.5, pickable=False)
        self.plotter.render()
        self.statusBar().showMessage("平面已更新，右键可重新设置该点，m键退出")
        self.confirm_plane_btn.setEnabled(True)

    def replace_point_near_cursor(self, point):
        """右键点击替换最近的点并重绘平面"""
        if not self.move_mode:
            return
        if not self.plane_points or len(self.plane_points) < 3:
            self.statusBar().showMessage("请先定义3个点作为平面")
            return

        # 找最近点
        plane_points_np = np.array(self.plane_points)
        distances = np.linalg.norm(plane_points_np - point, axis=1)
        nearest_idx = np.argmin(distances)
        # 删除旧点
        self.plotter.remove_actor(self.plane_point_names[nearest_idx])
        # 删除平面
        self.plotter.remove_actor("plane")

        # 执行更新
        def do_update(pt):
            # 更新点坐标
            self.plane_points[nearest_idx] = np.array(pt)

            # 先清理旧点
            for name in self.plane_point_names:
                try:
                    self.plotter.remove_actor(name)
                except:
                    pass
            self.plane_point_names = []

            # 重新绘制所有点
            for i, p in enumerate(self.plane_points):
                sphere = pv.Sphere(radius=0.3, center=p)
                self.plotter.add_mesh(sphere, color="red")

            # 删除旧平面
            try:
                self.plotter.remove_actor("plane")
            except:
                pass

            # 重新绘制平面
            self.update_plane()

        self.statusBar().showMessage("移动点模式已开启：右键点击新建点")
        self.plotter.disable_picking()
        self.plotter.enable_surface_point_picking(
            callback=do_update,
            left_clicking=False,
            show_message=True
        )

    def toggle_move_mode(self):
        """切换移动点模式"""
        if self.teeth_mesh is None or not hasattr(self, "plane_points") or len(self.plane_points) < 3:
            self.statusBar().showMessage("请先设置一个平面（3个点）")
            return

        self.move_mode = not self.move_mode
        if self.move_mode:
            self.confirm_plane_btn.setEnabled(False)
            self.statusBar().showMessage("移动点模式已开启：右键点击消除最近的点")
            self.plotter.disable_picking()
            self.plotter.enable_surface_point_picking(
                callback=self.replace_point_near_cursor,
                left_clicking=False,
                show_message=True
            )
        else:
            self.statusBar().showMessage("移动点模式已关闭")
            self.plotter.disable_picking()

    def confirm_plane(self):
        """确认平面：锁定并移除点，只保留平面"""
        if self.plane_normal is None:
            self.statusBar().showMessage("没有可确认的平面")
            return

        # 删除三个点
        if hasattr(self, "plane_point_names"):
            for name in self.plane_point_names:
                try:
                    self.plotter.remove_actor(name)
                except:
                    pass

        # 关闭移动模式和 picking
        self.move_mode = False
        self.plotter.disable_picking()

        self.statusBar().showMessage("平面已确认，请选择尖牙锚点，锚点须接近平面与模型的交线")
        self.plotter.render()

        self.choose_tooth_btn.setEnabled(True)
        self.set_plane_btn.setEnabled(True)
        self.set_plane_btn.setText("重新设置剖面")
        self.confirm_plane_btn.setEnabled(False)

        # 启用自由绘制按钮
        self.free_draw_btn.setEnabled(True)

    def choose_tooth(self):
        """
        启用点拾取，点击模型生成标记点
        :return:
        """
        self.statusBar().showMessage("请在模型上点击（最多2个点），右键清空...")
        self.plotter.disable_picking()
        self.plotter.enable_surface_point_picking(
            callback=self.add_point_at_cursor,
            left_clicking=False,
            show_message=True
        )

    def add_point_at_cursor(self, point):
        """
        添加2个点
        :param point:
        :return:
        """
        if self.teeth_mesh is None:
            self.statusBar().showMessage("请先加载牙齿模型")
            return

        if len(self.control_points) > 1:
            self.statusBar().showMessage("已经选择了2个点，按D清空后才能重新添加")
            self.draw_teeth_line_btn.setEnabled(True)
            return

        print("点击位置坐标:", point)

        # 生成小球
        sphere = pv.Sphere(radius=0.5, center=point)
        actor = self.plotter.add_mesh(sphere, color="blue", reset_camera=False)

        # 保存
        self.control_points.append(point)
        self.point_actors.append(actor)

        self.plotter.render()
        self.statusBar().showMessage(f"已添加 {len(self.control_points)} 个点")

        if len(self.control_points) > 1:
            self.statusBar().showMessage("已经选择了2个点，按D清空后才能重新添加")
            self.draw_teeth_line_btn.setEnabled(True)
            self.draw_teeth_U_btn.setEnabled(True)
            return

    def clear_pick_points(self):
        """
        清空所有拾取的点
        :return:
        """
        for actor in self.point_actors:
            self.plotter.remove_actor(actor)
        self.control_points = []
        self.point_actors = []

        # 清空U型点
        if hasattr(self, "u_curve_actors"):
            for actor in self.u_curve_actors:
                self.plotter.remove_actor(actor)
            self.u_curve_actors = []
        self.u_curve_points = []

        if self.temp_point_actor:
            self.plotter.remove_actor(self.temp_point_actor)
            self.temp_point_actor = None

        self.plotter.render()
        self.statusBar().showMessage("已清空所有点")

    def draw_teeth_line(self):
        """
        生成点到点之间的金属弓丝
        :return:
        """
        if len(self.control_points) != 2:
            QMessageBox.warning(self, "警告", "请先选择2个点")
            return
        try:
            # 世界x轴和y轴
            i = np.array([1, 0, 0])
            j = np.array([0, 1, 0])
            # 投影世界x轴
            dot_i = np.dot(i, self.plane_normal)
            v_x = i - dot_i * self.plane_normal
            dot_j = np.dot(j, self.plane_normal)
            v_y = j - dot_j * self.plane_normal

            # 归一化结果
            v_x = v_x / np.linalg.norm(v_x)
            v_y = v_y / np.linalg.norm(v_y)

            vector_sum = v_x + v_y
            # 计算方向
            magnitude = np.linalg.norm(vector_sum)
            direction_sum = vector_sum / magnitude

            print(v_x, v_y, self.plane_normal)

            # 获取两个控制点
            point_a = np.array([self.control_points[0][0] + v_x[0] * 10 + v_y[0] * 10,
                                self.control_points[0][1] + v_x[1] * 10 + v_y[1] * 10,
                                self.control_points[0][2] + v_x[2] * 10 + v_y[2] * 10])
            point_b = np.array([self.control_points[1][0] + v_x[0] * 10 + v_y[0] * 10,
                                self.control_points[1][1] + v_x[1] * 10 + v_y[1] * 10,
                                self.control_points[1][2] + v_x[2] * 10 + v_y[2] * 10])

            # 取等分点（5段 -> 6个点）
            num_div = 5
            division_points = np.linspace(0, 1, num_div + 1)
            base_points = [point_a * (1 - t) + point_b * t for t in division_points]

            # 生成投影后的点
            projected_points = [self.control_points[0]]  # 起点直接用A
            for pt in base_points[1:-1]:
                # 定义射线方向（往牙齿表面）
                direction = np.array([-direction_sum[0], -direction_sum[1], -direction_sum[2]])

                # 使用ray_trace寻找交点
                intersect_points, _ = self.teeth_mesh.ray_trace(pt, pt + direction * 100)
                if len(intersect_points) > 0:
                    # 取第一个交点
                    have_point = np.array([intersect_points[0][0] + v_x[0] * 0.3 + v_y[0] * 0.3,
                                           intersect_points[0][1] + v_x[1] * 0.3 + v_y[1] * 0.3,
                                           intersect_points[0][2] + v_x[2] * 0.3 + v_y[2] * 0.3])
                    projected_points.append(have_point)
                else:
                    # 如果没交点，就用原点
                    projected_points.append(pt)

            projected_points.append(self.control_points[1])  # 终点直接用B

            # 用投影后的点创建样条曲线
            new_spline = pv.Spline(projected_points, 200)

            # 用tube生成金属弓丝
            radius = self.radius
            wire = new_spline.tube(radius=radius)

            # 添加到场景
            self.plotter.add_mesh(wire, color="silver", name="wire", smooth_shading=True)
            self.plotter.render()

            self.statusBar().showMessage("已生成投影到牙齿表面的金属弓丝")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成弓丝时出错: {str(e)}")
            print(f"错误详情: {e}")

    def save_design_as_json(self):
        """
        保存当前设计为JSON文件（无论是否生成弓丝路径，都能保存）
        """
        if self.teeth_mesh is None:
            QMessageBox.warning(self, "警告", "请先加载模型")
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存设计为JSON", "", "JSON文件 (*.json)"
        )
        if file_path:
            try:
                data = {
                    "teeth_model_path": self.teeth_model_path,
                    "control_points": [list(map(float, pt)) for pt in self.control_points],
                    "plane_points": [list(map(float, pt)) for pt in self.plane_points],
                    "plane_point_names": [list(self.plane_point_names)],
                }
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                QMessageBox.information(self, "保存", "设计已保存为JSON文件")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存JSON时出错: {e}")

    def func_input_pt(self):
        """
        从JSON文件读取控制点并在模型中标记
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择JSON文件", "", "JSON文件 (*.json)"
        )

        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if "teeth_model_path" not in data:
                if self.teeth_model_path is None:
                    QMessageBox.warning(self, "警告", "JSON文件中未找到文件路径数据，请先导入模型")
                    return
            # 读取模型文件
            self.json_open = True
            self.teeth_model_path = data["teeth_model_path"]
            self.load_teeth_model()

            if "plane_points" not in data:
                QMessageBox.warning(self, "警告", "JSON文件中未找到剖面数据，请先设置剖面")
                return
            if "control_points" not in data:
                QMessageBox.warning(self, "警告", "JSON文件中未找到控制点数据，请先设置锚点")
                return

            # 画剖面
            self.plane_points = data["plane_points"]
            self.plane_point_names = data["plane_point_names"]
            if len(self.plane_points) == 3:
                self.update_plane()
            else:
                QMessageBox.warning(self, "警告", "JSON文件中剖面数据不足")

            # 画锚点和线
            control_points = data["control_points"]
            # 清空现有点
            self.clear_pick_points()
            # 添加新点
            for point in control_points:
                # 转换为numpy数组格式（与点击拾取的点格式一致）
                point_np = np.array(point)
                # 生成小球并添加到场景
                sphere = pv.Sphere(radius=0.5, center=point_np)
                actor = self.plotter.add_mesh(sphere, color="blue")
                # 保存点和actor
                self.control_points.append(point_np)
                self.point_actors.append(actor)
            self.plotter.render()
            self.statusBar().showMessage(f"已从JSON导入 {len(control_points)} 个控制点")
            self.choose_tooth_btn.setEnabled(True)
            # 如果导入2个点，启用绘制按钮
            if len(control_points) == 2:
                self.draw_teeth_line_btn.setEnabled(True)
                self.draw_teeth_U_btn.setEnabled(True)

        except Exception as e:
            QMessageBox.critical(self, "错误", f"读取JSON文件时出错: {str(e)}")

    def update_u_params(self):
        """
        更新U型曲的高度和宽度比例参数
        """
        try:
            u_height = float(self.u_height_input.text())
            u_width_ratio = float(self.u_width_input.text())
            radius = float(self.radius_input.text())
            if u_height <= 0:
                QMessageBox.warning(self, "警告", "高度必须为正数")
                return
            if u_width_ratio <= 0 or u_width_ratio >= 1:
                QMessageBox.warning(self, "警告", "宽度比例必须在0和1之间")
                return
            self.u_height = u_height
            self.u_width_ratio = u_width_ratio
            self.radius = radius
            self.statusBar().showMessage(
                f"已更新U型曲参数: 高度={u_height}, 宽度比例={u_width_ratio} 已更新前牙唇弓参数: 宽度={radius}")
        except ValueError:
            QMessageBox.warning(self, "警告", "请输入有效的数字")

    def draw_teeth_U(self):
        """
        可连续绘制多个U型金属弓丝，绿色点球会一直保留
        """
        self.statusBar().showMessage("请在模型上依次点击2个点以生成U型金属弓丝（右键清空）")
        self.plotter.disable_picking()
        self.u_curve_points = []

        u_height = self.u_height
        u_width_ratio = self.u_width_ratio

        # 记录U型曲数量，用于唯一命名
        if not hasattr(self, "u_curve_count"):
            self.u_curve_count = 0

        def estimate_normal(center_point, mesh, radius=5.0):
            """ 在mesh里找到center_point附近的点，并拟合平面法向量 """
            # 获取点云
            points = np.asarray(mesh.points)
            # 计算距离
            dists = np.linalg.norm(points - center_point, axis=1)
            neighbor_pts = points[dists < radius]

            # 去中心化
            mean_pt = neighbor_pts.mean(axis=0)
            centered = neighbor_pts - mean_pt

            # SVD分解
            _, _, vh = np.linalg.svd(centered, full_matrices=False)
            normal = vh[-1]  # 最小奇异值对应的方向 = 平面法向量

            return normal / np.linalg.norm(normal)

        def pick_callback(point):
            if len(self.u_curve_points) >= 2:
                self.statusBar().showMessage("已经选择了2个点，按D键清空后才能重新设置")
                return

            sphere = pv.Sphere(radius=0.5, center=point)
            actor = self.plotter.add_mesh(sphere, color="green", reset_camera=False)
            if not hasattr(self, "u_curve_actors"):
                self.u_curve_actors = []
            self.u_curve_actors.append(actor)
            self.u_curve_points.append(np.array(point))

            self.plotter.render()
            self.statusBar().showMessage(f"已添加 {len(self.u_curve_points)} 个U型点")

            if len(self.u_curve_points) == 2:
                try:
                    pt1 = self.u_curve_points[0]
                    pt2 = self.u_curve_points[1]
                    mid = (pt1 + pt2) / 2.0

                    # ✅ 根据点附近邻域拟合法向量
                    normal1 = estimate_normal(pt1, self.teeth_mesh, radius=5)
                    normal1 = np.array([normal1[0], normal1[1], 0])
                    print(normal1)
                    normal2 = estimate_normal(pt2, self.teeth_mesh, radius=5)

                    if self.plane_normal is not None:
                        normal = np.array(self.plane_normal)
                    else:
                        normal = np.array([0, 0, 1])

                    direction = -1 if self.u_dir_combo.currentText() == "向下" else 1

                    vec = pt2 - pt1
                    distance = float(self.distance_input.text())
                    temp = -1
                    if normal1[0] > 0:
                        temp *= -1
                    elif normal1[0] < 0:
                        temp *= 1
                    ctrl1 = pt1 + vec * u_width_ratio + direction * normal * u_height + normal1 * distance * temp
                    ctrl2 = pt2 - vec * u_width_ratio + direction * normal * u_height + normal1 * distance * temp
                    bend_pt = mid + direction * normal * u_height + normal1 * distance * temp

                    u_points = [pt1, ctrl1, bend_pt, ctrl2, pt2]
                    spline = pv.Spline(u_points, 200)
                    wire = spline.tube(radius=0.3)

                    # 每次用不同名字
                    if not hasattr(self, "u_curve_count"):
                        self.u_curve_count = 0
                    self.u_curve_count += 1
                    wire_name = f"wire_U_{self.u_curve_count}"
                    self.plotter.add_mesh(wire, color="silver", name=wire_name, smooth_shading=True)
                    self.plotter.render()
                    self.statusBar().showMessage(f"已生成第{self.u_curve_count}个U型金属弓丝")

                    # 不再清除绿色点球
                    self.u_curve_points = []

                except Exception as e:
                    QMessageBox.critical(self, "错误", f"生成U型弓丝时出错: {str(e)}")

        # 不再清除绿色点球
        self.u_curve_points = []

        self.plotter.enable_surface_point_picking(
            callback=pick_callback,
            left_clicking=False,
            show_message=True
        )

    def delete_u_curve(self):
        """
        删除最后一个U型曲及其控制点
        """
        if not hasattr(self, 'u_curve_count') or self.u_curve_count <= 0:
            self.statusBar().showMessage("没有可删除的U型曲")
            return
        wire_name = f"wire_U_{self.u_curve_count}"
        try:
            self.plotter.remove_actor(wire_name)
        except:
            pass
        if hasattr(self, 'u_curve_actors') and len(self.u_curve_actors) >= 2:
            for _ in range(2):
                if self.u_curve_actors:
                    actor = self.u_curve_actors.pop()
                    try:
                        self.plotter.remove_actor(actor)
                    except:
                        pass
        self.u_curve_count -= 1
        if self.u_curve_count <= 0:
            if hasattr(self, 'u_curve_actors'):
                del self.u_curve_actors
            if hasattr(self, 'u_curve_count'):
                del self.u_curve_count
        self.plotter.render()

    def toggle_free_draw_mode(self):
        """切换自由绘制模式"""
        if not self.free_draw_btn.text() == "结束自由绘制":
            # 进入自由绘制模式
            self.free_draw_btn.setText("结束自由绘制")
            self.free_draw_mode = True
            self.statusBar().showMessage("自由绘制模式: 右键点击添加或选择锚点")

            # 启用撤销按钮
            self.undo_free_draw_btn.setEnabled(True)

            # 禁用其他按钮以防止冲突
            self.set_controls_enabled(False)

            # 初始化历史栈
            self.free_draw_history = []
            # 初始化所有自由绘制相关变量
            self.free_draw_points = []
            self.free_draw_actors = []
            self.free_draw_line_actors = []
            self.selected_free_point = None
            self.save_free_draw_history()  # 保存初始空状态

            # 设置点拾取回调
            self.plotter.disable_picking()
            self.plotter.enable_surface_point_picking(
                callback=self.handle_free_draw_pick,
                left_clicking=False,  # 只使用右键
                show_message=True
            )
        else:
            # 退出自由绘制模式
            self.exit_free_draw_mode()

    def exit_free_draw_mode(self):
        """退出自由绘制模式"""
        self.free_draw_btn.setText("自由绘制")
        self.free_draw_mode = False
        self.selected_free_point = None
        self.plotter.disable_picking()

        # 禁用撤销按钮
        self.undo_free_draw_btn.setEnabled(False)

        # 重新启用其他控件
        self.set_controls_enabled(True)

        self.statusBar().showMessage("已退出自由绘制模式")

    def add_free_draw_point(self, point):
        """添加自由绘制点"""
        # 创建新点
        sphere = pv.Sphere(radius=0.5, center=point)
        actor = self.plotter.add_mesh(sphere, color="purple", reset_camera=False)

        # 保存点和actor
        if not hasattr(self, 'free_draw_points'):
            self.free_draw_points = []
        if not hasattr(self, 'free_draw_actors'):
            self.free_draw_actors = []

        self.free_draw_points.append(point)
        self.free_draw_actors.append(actor)

        # 如果有选中的点，则连接到新点
        if hasattr(self, 'selected_free_point') and self.selected_free_point is not None:
            start_point = self.free_draw_points[self.selected_free_point]
            line = pv.Line(start_point, point)
            tube = line.tube(radius=0.3)
            line_actor = self.plotter.add_mesh(tube, color="silver", reset_camera=False)
            if not hasattr(self, 'free_draw_line_actors'):
                self.free_draw_line_actors = []
            self.free_draw_line_actors.append(line_actor)

        # 选中新添加的点
        self.selected_free_point = len(self.free_draw_points) - 1
        self.highlight_selected_point(self.selected_free_point)

        self.plotter.render()
        self.statusBar().showMessage(f"已添加自由绘制点 {len(self.free_draw_points)}")

        # 保存历史（放在最后！）
        self.save_free_draw_history()

    def save_free_draw_history(self):
        """保存当前自由绘制状态到历史栈"""
        # 深拷贝点和线
        import copy
        points = copy.deepcopy(getattr(self, 'free_draw_points', []))
        actors = list(getattr(self, 'free_draw_actors', []))
        lines = list(getattr(self, 'free_draw_line_actors', [])) if hasattr(self, 'free_draw_line_actors') else []
        self.free_draw_history.append((points, actors, lines, self.selected_free_point))

    def undo_free_draw(self):
        """撤销自由绘制上一步"""
        if not self.free_draw_history or len(self.free_draw_history) <= 1:
            self.statusBar().showMessage("没有可撤销的操作")
            return

        # 弹出当前状态，恢复上一步
        self.free_draw_history.pop()
        points, actors, lines, selected_idx = self.free_draw_history[-1]

        # 清除当前所有点和线
        if hasattr(self, 'free_draw_actors'):
            for actor in self.free_draw_actors:
                try:
                    self.plotter.remove_actor(actor)
                except:
                    pass
        if hasattr(self, 'free_draw_line_actors'):
            for actor in self.free_draw_line_actors:
                try:
                    self.plotter.remove_actor(actor)
                except:
                    pass

        # 恢复历史快照
        self.free_draw_points = list(points)
        self.free_draw_actors = []
        for pt in points:
            sphere = pv.Sphere(radius=0.5, center=pt)
            actor = self.plotter.add_mesh(sphere, color="purple")
            self.free_draw_actors.append(actor)

        self.free_draw_line_actors = []
        # 这里恢复历史快照时，重新绘制历史中的线段
        for i in range(len(lines)):
            # 重新生成线段（因为actor不能直接复用）
            if i + 1 < len(points):
                start = points[i]
                end = points[i + 1]
                line = pv.Line(start, end)
                tube = line.tube(radius=0.3)
                line_actor = self.plotter.add_mesh(tube, color="silver")
                self.free_draw_line_actors.append(line_actor)

        self.selected_free_point = selected_idx
        self.highlight_selected_point(self.selected_free_point if self.selected_free_point is not None else -1)
        self.plotter.render()
        self.statusBar().showMessage("已撤销上一步操作")

    def handle_free_draw_pick(self, point):
        """处理自由绘制模式下的点拾取"""
        if not self.free_draw_mode:
            return

        # 检查是否点击了已有的自由绘制点
        point_selected = self.select_existing_free_point(point)

        if point_selected:
            # 如果选择了已有锚点，将其设为当前选中点
            # 不再保存历史！！！
            self.statusBar().showMessage(f"已选择点 {self.selected_free_point + 1}，继续右键添加新点")
        else:
            # 如果没有选择已有锚点，添加新点
            self.add_free_draw_point(point)

    def select_existing_free_point(self, point):
        """选择已有的自由绘制点"""
        if not hasattr(self, 'free_draw_points') or not self.free_draw_points:
            return False

        # 找到最近的点
        points_array = np.array(self.free_draw_points)
        distances = np.linalg.norm(points_array - point, axis=1)
        nearest_idx = np.argmin(distances)

        # 如果距离足够近，则选择该点
        if distances[nearest_idx] < 2.0:  # 阈值可调整
            self.selected_free_point = nearest_idx
            self.highlight_selected_point(nearest_idx)
            return True
        return False

    def highlight_selected_point(self, index):
        """高亮显示选中的点"""
        # 移除所有点的高亮
        if hasattr(self, 'free_draw_actors'):
            for actor in self.free_draw_actors:
                # 这里需要根据实际情况调整颜色设置方式
                # PyVista的actor可能有不同的颜色设置方式
                try:
                    actor.GetProperty().SetColor(0.5, 0, 0.5)  # 紫色
                except:
                    pass

        # 高亮选中的点
        if hasattr(self, 'free_draw_actors') and 0 <= index < len(self.free_draw_actors):
            try:
                self.free_draw_actors[index].GetProperty().SetColor(1, 0, 0)  # 红色
            except:
                pass

        self.plotter.render()

    def set_controls_enabled(self, enabled):
        """批量启用/禁用除自由绘制相关外的控件"""
        self.set_plane_btn.setEnabled(enabled)
        self.confirm_plane_btn.setEnabled(enabled)
        self.choose_tooth_btn.setEnabled(enabled)
        self.draw_teeth_line_btn.setEnabled(enabled)
        self.draw_teeth_U_btn.setEnabled(enabled)
        self.input_json_btn.setEnabled(enabled)
        self.save_json_btn.setEnabled(enabled)
        # 注意：不要在这里控制 self.free_draw_btn 和 self.undo_free_draw_btn


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DentalApplianceDesigner()
    window.show()
    sys.exit(app.exec_())
