import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import os
import json
import glob

class BatchConfigWindow:
    def __init__(self, root, prob_id):
        self.root = root
        self.prob_id = prob_id
        self.test_dir = os.path.join("problems", prob_id, "tests")
        self.config_path = os.path.join("problems", prob_id, "batches.json")
        
        self.batches = {} 
        self.test_mapping = {} 
        self.inputs = [] 
        self.combos = [] 
        
        self.check_requirements()

    def check_requirements(self):
        if not os.path.exists(self.test_dir):
            messagebox.showerror("Lỗi", f"Bài tập '{self.prob_id}' chưa có thư mục test!", parent=self.root)
            return
        
        self.inputs = sorted(glob.glob(os.path.join(self.test_dir, "**", "*.inp"), recursive=True))
        if not self.inputs:
            messagebox.showinfo("Thông báo", "Không tìm thấy file .inp nào.", parent=self.root)
            return

        self.show_window()

    def show_window(self):
        self.top = tk.Toplevel(self.root)
        self.top.title(f"Cấu hình Subtask (IOI): {self.prob_id}")
        self.top.geometry("1100x650")
        self.top.transient(self.root)
        
        self.load_data()
        
        # PanedWindow
        paned = tk.PanedWindow(self.top, orient=tk.HORIZONTAL)
        paned.pack(fill='both', expand=True, padx=10, pady=10)

        left_panel = ttk.LabelFrame(paned, text="1. Danh sách Subtask (Batch)")
        right_panel = ttk.Frame(paned)
        
        paned.add(left_panel, minsize=400)
        paned.add(right_panel, minsize=400)

        # === LEFT PANEL ===
        cols = ("Name", "Points", "Count", "Range")
        self.tree_batch = ttk.Treeview(left_panel, columns=cols, show='headings')
        self.tree_batch.heading("Name", text="Tên Subtask"); self.tree_batch.column("Name", width=80)
        self.tree_batch.heading("Points", text="Điểm"); self.tree_batch.column("Points", width=50, anchor='center')
        self.tree_batch.heading("Count", text="SL"); self.tree_batch.column("Count", width=40, anchor='center')
        self.tree_batch.heading("Range", text="Phạm vi Test"); self.tree_batch.column("Range", width=150)
        
        self.tree_batch.pack(fill='both', expand=True, padx=5, pady=5)
        self.tree_batch.bind("<Double-1>", self.edit_batch)
        
        btn_frame = ttk.Frame(left_panel)
        btn_frame.pack(fill='x', pady=5)
        
        row1 = ttk.Frame(btn_frame)
        row1.pack(fill='x')
        ttk.Button(row1, text="Thêm", command=self.add_batch).pack(side='left', padx=2, fill='x', expand=True)
        ttk.Button(row1, text="Sửa", command=self.edit_batch).pack(side='left', padx=2, fill='x', expand=True)
        ttk.Button(row1, text="Xóa", command=self.del_batch).pack(side='left', padx=2, fill='x', expand=True)
        
        row2 = ttk.Frame(btn_frame)
        row2.pack(fill='x', pady=5)
        ttk.Button(row2, text="↑ Lên", command=self.move_up).pack(side='left', padx=2, fill='x', expand=True)
        ttk.Button(row2, text="↓ Xuống", command=self.move_down).pack(side='left', padx=2, fill='x', expand=True)
        
        ttk.Separator(btn_frame, orient='horizontal').pack(fill='x', pady=5)
        ttk.Button(btn_frame, text=" Chia Test tự động theo tỷ lệ điểm", command=self.auto_distribute_by_points).pack(fill='x', padx=2)

        # === RIGHT PANEL ===
        
        # 1. Bulk Assign
        bulk_frame = ttk.LabelFrame(right_panel, text="2. Gán hàng loạt (Thủ công)")
        bulk_frame.pack(fill='x', pady=(0, 10))
        
        f_inner = ttk.Frame(bulk_frame)
        f_inner.pack(padx=5, pady=5)
        
        ttk.Label(f_inner, text="Từ:").pack(side='left', padx=2)
        self.spin_start = ttk.Spinbox(f_inner, from_=1, to=len(self.inputs), width=5)
        self.spin_start.set(1)
        self.spin_start.pack(side='left', padx=2)
        
        ttk.Label(f_inner, text="Đến:").pack(side='left', padx=2)
        self.spin_end = ttk.Spinbox(f_inner, from_=1, to=len(self.inputs), width=5)
        self.spin_end.set(len(self.inputs))
        self.spin_end.pack(side='left', padx=2)
        
        ttk.Label(f_inner, text="Gán vào:").pack(side='left', padx=5)
        self.cb_bulk_batch = ttk.Combobox(f_inner, state="readonly", width=12)
        self.cb_bulk_batch.pack(side='left', padx=2)
        
        ttk.Button(f_inner, text="Áp dụng", command=self.apply_bulk).pack(side='left', padx=10)

        # 2. Detailed List
        list_frame = ttk.LabelFrame(right_panel, text="3. Chi tiết từng Test Case")
        list_frame.pack(fill='both', expand=True)

        container = ttk.Frame(list_frame)
        container.pack(fill='both', expand=True, padx=5, pady=5)

        self.canvas = tk.Canvas(container)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.scroll_frame = ttk.Frame(self.canvas)
        
        self.scroll_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        # BIND MOUSE SCROLL
        self.bind_mouse_scroll(self.canvas)
        self.bind_mouse_scroll(self.scroll_frame)

        # Header
        ttk.Label(self.scroll_frame, text="STT", font="Arial 9 bold").grid(row=0, column=0, padx=5, pady=5)
        ttk.Label(self.scroll_frame, text="Tên Test Case", font="Arial 9 bold").grid(row=0, column=1, padx=5, pady=5, sticky='w')
        ttk.Label(self.scroll_frame, text="Subtask", font="Arial 9 bold").grid(row=0, column=2, padx=5, pady=5, sticky='w')
        
        self.combos = [] 
        for idx, inp in enumerate(self.inputs):
            test_name = os.path.relpath(inp, self.test_dir).replace(".inp", "")
            
            lbl_idx = ttk.Label(self.scroll_frame, text=str(idx+1))
            lbl_idx.grid(row=idx+1, column=0, padx=5, pady=2)
            
            lbl_name = ttk.Label(self.scroll_frame, text=test_name)
            lbl_name.grid(row=idx+1, column=1, padx=5, pady=2, sticky='w')
            
            self.bind_mouse_scroll(lbl_idx)
            self.bind_mouse_scroll(lbl_name)

            cb = ttk.Combobox(self.scroll_frame, state="readonly", width=15)
            # Sự kiện cập nhật realtime
            cb.bind("<<ComboboxSelected>>", lambda e: self.update_stats_only())
            
            self.bind_combo_scroll(cb)
            
            cb.grid(row=idx+1, column=2, padx=5, pady=2)
            self.combos.append(cb)

        ttk.Button(self.top, text="LƯU CẤU HÌNH", command=self.save_config).pack(side='bottom', fill='x', padx=10, pady=10)

        self.refresh_ui()

    # --- SCROLL HELPERS ---
    def bind_mouse_scroll(self, widget):
        widget.bind("<MouseWheel>", self.on_mousewheel)
        widget.bind("<Button-4>", self.on_mousewheel)
        widget.bind("<Button-5>", self.on_mousewheel)

    def bind_combo_scroll(self, combo):
        combo.bind("<MouseWheel>", self.on_combo_scroll)
        combo.bind("<Button-4>", self.on_combo_scroll)
        combo.bind("<Button-5>", self.on_combo_scroll)

    def on_mousewheel(self, event):
        if event.num == 5 or event.delta < 0: self.canvas.yview_scroll(1, "units")
        elif event.num == 4 or event.delta > 0: self.canvas.yview_scroll(-1, "units")

    def on_combo_scroll(self, event):
        self.on_mousewheel(event)
        return "break"

    # --- LOGIC ---
    def load_data(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    data = json.load(f)
                    self.batches = data.get("batches", {})
                    self.test_mapping = data.get("mapping", {})
            except: pass
        else:
            self.batches = {"Sub1": 100}
            for inp in self.inputs:
                name = os.path.relpath(inp, self.test_dir).replace(".inp", "")
                self.test_mapping[name] = "Sub1"

    def refresh_ui(self):
        # Redraw Treeview from scratch
        for i in self.tree_batch.get_children(): self.tree_batch.delete(i)
        
        batch_names = list(self.batches.keys())
        self.cb_bulk_batch['values'] = batch_names
        if batch_names: self.cb_bulk_batch.current(0)
        
        batch_indices = {name: [] for name in batch_names}

        # Update Comboboxes & Rebuild stats map
        for idx, inp in enumerate(self.inputs):
            test_name = os.path.relpath(inp, self.test_dir).replace(".inp", "")
            cb = self.combos[idx]
            cb['values'] = batch_names
            
            current_batch = self.test_mapping.get(test_name, "")
            
            if current_batch not in batch_names:
                if batch_names:
                    cb.current(0)
                    self.test_mapping[test_name] = batch_names[0]
                    batch_indices[batch_names[0]].append(idx + 1)
                else: 
                    cb.set("")
            else: 
                cb.set(current_batch)
                batch_indices[current_batch].append(idx + 1)

        # Fill Treeview
        for name, pts in self.batches.items():
            indices = batch_indices.get(name, [])
            count = len(indices)
            range_str = self.format_ranges(indices)
            self.tree_batch.insert("", "end", values=(name, pts, count, range_str))

    def update_stats_only(self):
        """Cập nhật nhanh bảng thống kê khi Combobox thay đổi"""
        # 1. Cập nhật mapping từ UI
        for idx, cb in enumerate(self.combos):
            val = cb.get()
            if val:
                inp_path = self.inputs[idx]
                test_name = os.path.relpath(inp_path, self.test_dir).replace(".inp", "")
                self.test_mapping[test_name] = val

        # 2. Tính lại chỉ số
        batch_names = list(self.batches.keys())
        batch_indices = {name: [] for name in batch_names}
        
        for idx, inp in enumerate(self.inputs):
            test_name = os.path.relpath(inp, self.test_dir).replace(".inp", "")
            b_name = self.test_mapping.get(test_name)
            if b_name in batch_indices:
                batch_indices[b_name].append(idx + 1)
                
        # 3. Update Treeview (SỬA LỖI KIỂU DỮ LIỆU TẠI ĐÂY)
        for item in self.tree_batch.get_children():
            # Lấy giá trị hiện tại trên bảng
            vals = self.tree_batch.item(item)['values']
            b_name = str(vals[0]) # <--- QUAN TRỌNG: Ép kiểu về string
            pts = float(vals[1])
            
            indices = batch_indices.get(b_name, [])
            count = len(indices)
            range_str = self.format_ranges(indices)
            
            self.tree_batch.item(item, values=(b_name, pts, count, range_str))

    def format_ranges(self, indices):
        if not indices: return ""
        indices.sort()
        ranges = []
        start = indices[0]
        prev = start
        
        for x in indices[1:]:
            if x != prev + 1:
                if start == prev: ranges.append(f"{start}")
                else: ranges.append(f"{start}-{prev}")
                start = x
            prev = x
        
        if start == prev: ranges.append(f"{start}")
        else: ranges.append(f"{start}-{prev}")
        
        return ", ".join(ranges)

    # --- ACTIONS ---
    def move_up(self):
        sel = self.tree_batch.selection()
        if not sel: return
        i = self.tree_batch.index(sel[0])
        if i > 0:
            self.tree_batch.move(sel[0], self.tree_batch.parent(sel[0]), i-1)
            self.sync_batches_from_tree()

    def move_down(self):
        sel = self.tree_batch.selection()
        if not sel: return
        i = self.tree_batch.index(sel[0])
        last = len(self.tree_batch.get_children())
        if i < last - 1:
            self.tree_batch.move(sel[0], self.tree_batch.parent(sel[0]), i+1)
            self.sync_batches_from_tree()

    def sync_batches_from_tree(self):
        new_batches = {}
        for item in self.tree_batch.get_children():
            vals = self.tree_batch.item(item)['values']
            name = str(vals[0]) # Ép kiểu string
            pts = float(vals[1])
            new_batches[name] = pts
        self.batches = new_batches

    def add_batch(self):
        name = simpledialog.askstring("Thêm", "Tên Subtask (VD: Sub1):", parent=self.top)
        if name:
            name = name.strip()
            if name in self.batches:
                messagebox.showerror("Lỗi", "Tên Subtask đã tồn tại", parent=self.top); return
            try:
                pts = simpledialog.askfloat("Điểm", f"Điểm số cho {name}:", parent=self.top, minvalue=0, maxvalue=1000)
                if pts is not None:
                    self.batches[name] = pts
                    self.refresh_ui()
            except: pass

    def edit_batch(self, event=None):
        sel = self.tree_batch.selection()
        if not sel: return
        old_name = str(self.tree_batch.item(sel[0])['values'][0])
        old_pts = float(self.tree_batch.item(sel[0])['values'][1])
        
        new_name = simpledialog.askstring("Sửa", f"Tên mới cho '{old_name}':", initialvalue=old_name, parent=self.top)
        if not new_name: return
        new_name = new_name.strip()
        if new_name != old_name and new_name in self.batches:
            messagebox.showerror("Lỗi", "Tên đã tồn tại!", parent=self.top); return
        new_pts = simpledialog.askfloat("Điểm", f"Điểm số cho {new_name}:", initialvalue=old_pts, parent=self.top, minvalue=0)
        if new_pts is None: return

        # Giữ nguyên vị trí
        new_batches = {}
        for k, v in self.batches.items():
            if k == old_name: new_batches[new_name] = new_pts
            else: new_batches[k] = v
        self.batches = new_batches
        
        for tname, bname in self.test_mapping.items():
            if bname == old_name: self.test_mapping[tname] = new_name
            
        self.refresh_ui()

    def del_batch(self):
        sel = self.tree_batch.selection()
        if sel:
            name = str(self.tree_batch.item(sel[0])['values'][0])
            if messagebox.askyesno("Xóa", f"Xóa subtask {name}?", parent=self.top):
                del self.batches[name]
                for t, b in self.test_mapping.items():
                    if b == name: self.test_mapping[t] = ""
                self.refresh_ui()

    def apply_bulk(self):
        target_batch = self.cb_bulk_batch.get()
        if not target_batch:
            messagebox.showerror("Lỗi", "Chưa chọn Subtask!", parent=self.top); return
        try:
            start_idx = int(self.spin_start.get()) - 1
            end_idx = int(self.spin_end.get()) - 1
        except: messagebox.showerror("Lỗi", "Số thứ tự lỗi", parent=self.top); return

        if start_idx < 0 or end_idx >= len(self.inputs) or start_idx > end_idx:
            messagebox.showerror("Lỗi", "Khoảng test sai", parent=self.top); return

        for i in range(start_idx, end_idx + 1):
            inp_path = self.inputs[i]
            test_name = os.path.relpath(inp_path, self.test_dir).replace(".inp", "")
            self.test_mapping[test_name] = target_batch
            
        self.refresh_ui()

    def auto_distribute_by_points(self):
        if not self.batches: return
        total_points = sum(self.batches.values())
        if total_points == 0:
            messagebox.showerror("Lỗi", "Tổng điểm bằng 0.", parent=self.top); return
            
        total_tests = len(self.inputs)
        ordered_batches = []
        for item in self.tree_batch.get_children():
            vals = self.tree_batch.item(item)['values']
            name = str(vals[0])
            pts = float(vals[1])
            ordered_batches.append((name, pts))
            
        current_test_idx = 0
        for i, (bname, pts) in enumerate(ordered_batches):
            if i == len(ordered_batches) - 1: count = total_tests - current_test_idx
            else: count = int(round((pts / total_points) * total_tests))
            
            end_idx = min(current_test_idx + count, total_tests)
            for j in range(current_test_idx, end_idx):
                inp_path = self.inputs[j]
                test_name = os.path.relpath(inp_path, self.test_dir).replace(".inp", "")
                self.test_mapping[test_name] = bname
            current_test_idx = end_idx
            
        self.refresh_ui()
        messagebox.showinfo("Xong", "Đã chia test tự động!", parent=self.top)

    def save_config(self):
        self.sync_batches_from_tree()
        for idx, cb in enumerate(self.combos):
            val = cb.get()
            if val:
                inp_path = self.inputs[idx]
                test_name = os.path.relpath(inp_path, self.test_dir).replace(".inp", "")
                self.test_mapping[test_name] = val
            
        data = {"batches": self.batches, "mapping": self.test_mapping}
        try:
            with open(self.config_path, "w") as f: json.dump(data, f, indent=4)
            messagebox.showinfo("Thành công", "Đã lưu cấu hình IOI Batch!", parent=self.top)
            self.top.destroy()
        except Exception as e: messagebox.showerror("Lỗi", str(e), parent=self.top)