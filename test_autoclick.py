# -*- coding: utf-8 -*-
"""
AutoClick 功能测试（基于 Tk 真实控件 + 模拟鼠标/弹窗，避免实际移动鼠标）

运行：python test_autoclick.py
"""
import os
import sys
import tempfile
import unittest
import tkinter as tk
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
import radiobutton as rb
import buttons as bt


class FakeMessageBox:
    """记录 messagebox 调用，避免弹窗阻塞"""
    def __init__(self):
        self.info = []
        self.warn = []
        self.error = []

    def showinfo(self, title, message, *a, **k):
        self.info.append((title, message))

    def showwarning(self, title, message, *a, **k):
        self.warn.append((title, message))

    def showerror(self, title, message, *a, **k):
        self.error.append((title, message))


class AutoClickTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()
        cls.scroll = tk.Frame(cls.root)
        rb.scrollable_frame = cls.scroll

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        # 每个用例从“只有一个空白操作组”开始
        rb.clear_all()
        bt.mainWindow = self.root
        bt.is_running = False
        bt._repeat_running = False
        # 默认不真正移动鼠标；需要时可覆盖
        self.msg = FakeMessageBox()
        bt.messagebox = self.msg
        # 记录被调用的操作
        self.calls = []
        self._orig = {
            'click': bt.click, 'doubleClick': bt.doubleClick,
            'rightClick': bt.rightClick, 'move': bt.move,
            'pressdown': bt.pressdown, 'release': bt.release,
            'delay': bt.delay, 'sleep': bt.time.sleep,
            'operation_delay': bt.operation_delay,
            'rb_messagebox': rb.messagebox,
        }
        bt.click = lambda x, y: self.calls.append(('click', x, y))
        bt.doubleClick = lambda x, y: self.calls.append(('doubleClick', x, y))
        bt.rightClick = lambda x, y: self.calls.append(('rightClick', x, y))
        bt.move = lambda x, y: self.calls.append(('move', x, y))
        bt.pressdown = lambda x, y: self.calls.append(('pressdown', x, y))
        bt.release = lambda: self.calls.append(('release',))
        bt.delay = lambda t: self.calls.append(('delay', t))
        bt.time.sleep = lambda s: None
        bt.operation_delay = 0.0

    def tearDown(self):
        for k, v in self._orig.items():
            if k == 'rb_messagebox':
                setattr(rb, k, v)
            else:
                setattr(bt, k, v)

    def _fill_coord(self, group_idx, x, y):
        widgets = rb.input_frame_groups[group_idx].winfo_children()
        widgets[1].delete(0, tk.END)
        widgets[1].insert(0, str(x))
        widgets[3].delete(0, tk.END)
        widgets[3].insert(0, str(y))

    def test_new_group_defaults_to_click(self):
        self.assertEqual(len(rb.radiogroups), 1)
        self.assertEqual(rb.radiogroups[0].get(), 0)
        self.assertEqual(len(rb.input_frame_groups[0].winfo_children()), 4)
        self.assertEqual(len(rb.group_containers), 1)

    def test_update_radio_group_switches_inputs(self):
        # 坐标操作 -> 4 个控件 (X/Y)
        rb.updateRadioGroup(0)
        self.assertEqual(len(rb.input_frame_groups[0].winfo_children()), 4)
        # 延迟操作 -> 2 个控件 (标签 + 输入框)
        rb.radiogroups[0].set(6)
        rb.updateRadioGroup(0)
        self.assertEqual(len(rb.input_frame_groups[0].winfo_children()), 2)
        # 释放操作 -> 0 个输入控件
        rb.radiogroups[0].set(5)
        rb.updateRadioGroup(0)
        self.assertEqual(len(rb.input_frame_groups[0].winfo_children()), 0)

    def test_delete_group_keeps_at_least_one(self):
        rb.newRadioGroup()
        rb.newRadioGroup()
        self.assertEqual(len(rb.radiogroups), 3)
        rb.delete_group(rb.group_containers[0])
        self.assertEqual(len(rb.radiogroups), 2)
        rb.delete_group(rb.group_containers[0])
        self.assertEqual(len(rb.radiogroups), 1)
        # 最后一个组不允许删除
        rb.delete_group(rb.group_containers[0])
        self.assertEqual(len(rb.radiogroups), 1)

    def test_parse_coords_valid_and_invalid(self):
        widgets = rb.input_frame_groups[0].winfo_children()
        self._fill_coord(0, 100, 150)
        self.assertEqual(bt._parse_coords(widgets), (100, 150))
        # 非数字
        widgets[1].delete(0, tk.END)
        widgets[1].insert(0, "abc")
        with self.assertRaises(ValueError):
            bt._parse_coords(widgets)
        # 负数（超出屏幕左/上边界）
        self._fill_coord(0, -1, 10)
        with self.assertRaises(ValueError):
            bt._parse_coords(widgets)

    def test_parse_delay_valid_and_invalid(self):
        rb.radiogroups[0].set(6)
        rb.updateRadioGroup(0)
        widgets = rb.input_frame_groups[0].winfo_children()
        widgets[1].insert(0, "0.5")
        self.assertAlmostEqual(bt._parse_delay(widgets), 0.5)
        widgets[1].delete(0, tk.END)
        widgets[1].insert(0, "-1")
        with self.assertRaises(ValueError):
            bt._parse_delay(widgets)

    def test_operation_plan_single_group_executes(self):
        """回归：只有一组操作时也能执行（修复前会被“没有可执行的操作”拒绝）"""
        self._fill_coord(0, 100, 150)
        bt.operationPlan()
        self.assertEqual(self.calls, [('click', 100, 150)])
        self.assertEqual(len(self.msg.error), 0)
        self.assertEqual(len(self.msg.info), 1)
        self.assertIn("成功：1", self.msg.info[0][1])
        self.assertIn("失败：0", self.msg.info[0][1])

    def test_operation_plan_collects_errors_in_one_dialog(self):
        # 第一组有效，第二组（延迟）留空 -> 解析报错
        self._fill_coord(0, 200, 250)
        rb.newRadioGroup()
        rb.radiogroups[1].set(6)
        rb.updateRadioGroup(1)
        bt.operationPlan()
        self.assertEqual(self.calls, [('click', 200, 250)])
        self.assertEqual(len(self.msg.error), 0)
        self.assertEqual(len(self.msg.info), 1)
        self.assertIn("失败：1", self.msg.info[0][1])
        self.assertIn("错误详情", self.msg.info[0][1])

    def test_repeat_operation_accepts_single_group(self):
        """回归：重复执行也允许只剩一组操作"""
        self._fill_coord(0, 50, 60)
        bt.repeatOperation()
        self.assertEqual(len(self.msg.error), 0)
        # 不应显示“没有可执行的操作”
        self.assertTrue(all("没有可执行的操作" not in m[1] for m in self.msg.error))

    def test_add_new_group_blocked_when_coordinate_empty(self):
        """参数为空时不允许新建操作"""
        fake = FakeMessageBox()
        rb.messagebox = fake
        # 当前组为坐标类型且 X/Y 为空
        rb.add_new_group()
        self.assertEqual(len(rb.radiogroups), 1)
        self.assertEqual(len(fake.error), 1)

    def test_add_new_group_blocked_when_delay_empty(self):
        fake = FakeMessageBox()
        rb.messagebox = fake
        rb.radiogroups[0].set(6)
        rb.updateRadioGroup(0)
        rb.add_new_group()
        self.assertEqual(len(rb.radiogroups), 1)
        self.assertEqual(len(fake.error), 1)

    def test_add_new_group_allowed_when_params_valid(self):
        fake = FakeMessageBox()
        rb.messagebox = fake
        self._fill_coord(0, 100, 200)
        rb.add_new_group()
        self.assertEqual(len(rb.radiogroups), 2)
        self.assertEqual(len(fake.error), 0)

    def test_add_new_group_allowed_for_release(self):
        fake = FakeMessageBox()
        rb.messagebox = fake
        rb.radiogroups[0].set(5)
        rb.updateRadioGroup(0)
        rb.add_new_group()
        self.assertEqual(len(rb.radiogroups), 2)
        self.assertEqual(len(fake.error), 0)

    def test_delete_last_group_unlocks_previous(self):
        """删除当前(最后)操作组后，上一组应恢复可编辑"""
        self._fill_coord(0, 100, 200)
        rb.add_new_group()
        self.assertEqual(len(rb.radiogroups), 2)
        # 删除最后一组后回到上一组，且上一组恢复为可编辑状态
        rb.delete_group(rb.group_containers[-1])
        self.assertEqual(len(rb.radiogroups), 1)
        self.assertEqual(rb.radiobutton_groups[0][0]['state'], 'normal')
        self.assertEqual(rb.input_frame_groups[0].winfo_children()[1]['state'], 'normal')

    def test_delete_button_removes_group(self):
        """回归：点击 ✕ 按钮应真正删除新建的操作组"""
        self._fill_coord(0, 100, 200)
        rb.add_new_group()
        self.assertEqual(len(rb.radiogroups), 2)

        last = rb.group_containers[-1]
        del_btn = None
        for c in last.winfo_children():
            if isinstance(c, tk.Button) and c['text'] == '✕':
                del_btn = c
                break

        self.assertIsNotNone(del_btn)
        del_btn.invoke()
        self.assertEqual(len(rb.radiogroups), 1)
        # 删回上一组后可编辑
        self.assertEqual(rb.radiobutton_groups[0][0]['state'], 'normal')

    def test_menubar_invalid_delay_uses_messagebox(self):
        """回归：菜单修改延迟输入非法内容时不再崩溃（messagebox 已正确导入）"""
        import menubar as mb
        mb.mainWindow = self.root
        mb.messagebox = FakeMessageBox()
        mb.changetime()

        top = None
        for w in self.root.winfo_children():
            if isinstance(w, tk.Toplevel) and w.title() == '修改捕获位置静止时间':
                top = w
                break
        self.assertIsNotNone(top)
        top.withdraw()

        # 收集该窗口里的 Entry 与按钮
        entries, buttons = [], []

        def walk(w):
            for c in w.winfo_children():
                if isinstance(c, tk.Entry):
                    entries.append(c)
                if isinstance(c, tk.Button):
                    buttons.append(c)
                walk(c)

        walk(top)
        self.assertTrue(entries)
        entries[0].insert(0, "abc")
        confirm = [b for b in buttons if b['text'] == '确认'][0]
        confirm.invoke()

        # 应调用 showerror 而不是崩溃
        self.assertEqual(len(mb.messagebox.error), 1)
        self.assertIn("请输入有效数字", mb.messagebox.error[0][1])
        top.destroy()

    def test_save_open_plan_roundtrip(self):
        """保存后重新打开，计划内容应被正确恢复"""
        self._fill_coord(0, 120, 240)
        rb.newRadioGroup()
        rb.radiogroups[1].set(6)
        rb.updateRadioGroup(1)
        rb.input_frame_groups[1].winfo_children()[1].insert(0, "0.5")

        fd = tempfile.NamedTemporaryFile(suffix=".txt", delete=False)
        tmp = fd.name
        fd.close()

        # 模拟文件对话框，固定返回临时路径
        bt.filedialog = SimpleNamespace(
            asksaveasfilename=lambda **k: tmp,
            askopenfilename=lambda **k: tmp,
        )

        bt.savePlan()
        self.assertTrue(os.path.exists(tmp))
        with open(tmp, "r", encoding="utf-8") as f:
            saved = f.read().strip()
        self.assertEqual(saved, "cl(120,240) dl(0.5)")

        # 重新打开：openPlan 会清空并重建操作组
        bt.openPlan()
        self.assertEqual(len(rb.radiogroups), 2)
        self.assertEqual(rb.radiogroups[0].get(), 0)
        self.assertEqual(rb.radiogroups[1].get(), 6)
        w0 = rb.input_frame_groups[0].winfo_children()
        self.assertEqual(w0[1].get(), "120")
        self.assertEqual(w0[3].get(), "240")
        w1 = rb.input_frame_groups[1].winfo_children()
        self.assertEqual(w1[1].get(), "0.5")

        os.unlink(tmp)


if __name__ == '__main__':
    unittest.main(verbosity=2)
