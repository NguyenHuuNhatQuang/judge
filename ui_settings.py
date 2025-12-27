import tkinter as tk
from tkinter import ttk, messagebox
import database

class SettingsTab:
    def __init__(self, notebook, root, submit_tab_ref):
        self.root = root
        self.submit_tab = submit_tab_ref # Tham chiếu để cập nhật danh sách bên tab Nộp bài
        
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Cấu hình Ngôn ngữ")
        
        self.setup_ui()

    def setup_ui(self):
        # Chia layout thành 2 cột: Trái (Danh sách) - Phải (Form sửa)
        self.frame.columnconfigure(0, weight=1)
        self.frame.columnconfigure(1, weight=2)

        # === CỘT TRÁI: DANH SÁCH NGÔN NGỮ ===
        left_panel = ttk.LabelFrame(self.frame, text="Danh sách ngôn ngữ")
        left_panel.grid(row=0, column=0, sticky='nsew', padx=10, pady=10)
        
        # Treeview hiển thị
        columns = ("Ext",)
        self.tree = ttk.Treeview(left_panel, columns=columns, show='tree headings')
        self.tree.heading("#0", text="Tên ngôn ngữ")
        self.tree.column("#0", width=120, anchor='w')
        self.tree.heading("Ext", text="Đuôi file")
        self.tree.column("Ext", width=80, anchor='center')
        
        self.tree.pack(fill='both', expand=True, padx=5, pady=5)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # === CỘT PHẢI: FORM CẤU HÌNH ===
        right_panel = ttk.LabelFrame(self.frame, text="Chi tiết cấu hình")
        right_panel.grid(row=0, column=1, sticky='nsew', padx=10, pady=10)

        # Tên ngôn ngữ
        ttk.Label(right_panel, text="Tên hiển thị (Ví dụ: C++, Python):").pack(anchor='w', padx=5, pady=(10, 2))
        self.ent_name = ttk.Entry(right_panel)
        self.ent_name.pack(fill='x', padx=5, pady=2)

        # Đuôi file
        ttk.Label(right_panel, text="Đuôi mở rộng (Ví dụ: .cpp, .py):").pack(anchor='w', padx=5, pady=(10, 2))
        self.ent_ext = ttk.Entry(right_panel)
        self.ent_ext.pack(fill='x', padx=5, pady=2)

        # Lệnh biên dịch
        ttk.Label(right_panel, text="Lệnh Biên dịch (Compile Command):").pack(anchor='w', padx=5, pady=(10, 2))
        lbl_hint1 = ttk.Label(right_panel, text="Placeholder: {src} = file nguồn, {exe} = file đích (bỏ trống nếu không cần)", 
                              font=("Arial", 8, "italic"), foreground="gray")
        lbl_hint1.pack(anchor='w', padx=5)
        self.ent_comp = ttk.Entry(right_panel)
        self.ent_comp.pack(fill='x', padx=5, pady=2)

        # Lệnh chạy
        ttk.Label(right_panel, text="Lệnh Chạy (Run Command):").pack(anchor='w', padx=5, pady=(10, 2))
        lbl_hint2 = ttk.Label(right_panel, text="Ví dụ: {exe} hoặc python {src}", 
                              font=("Arial", 8, "italic"), foreground="gray")
        lbl_hint2.pack(anchor='w', padx=5)
        self.ent_run = ttk.Entry(right_panel)
        self.ent_run.pack(fill='x', padx=5, pady=2)

        # Nút bấm
        btn_frame = ttk.Frame(right_panel)
        btn_frame.pack(pady=20, fill='x')
        
        ttk.Button(btn_frame, text="Lưu / Cập nhật", command=self.save_lang).pack(side='left', padx=5, expand=True, fill='x')
        ttk.Button(btn_frame, text="Xóa", command=self.delete_lang).pack(side='left', padx=5, expand=True, fill='x')
        ttk.Button(btn_frame, text="Nhập lại (Reset)", command=self.clear_form).pack(side='left', padx=5, expand=True, fill='x')

        # Load dữ liệu ban đầu
        self.load_list()

    def load_list(self):
        # Xóa cũ
        for i in self.tree.get_children():
            self.tree.delete(i)
        
        # Load mới từ DB
        for row in database.get_all_languages():
            # row: (name, ext, compile_cmd, run_cmd)
            # Lưu compile và run vào hidden values hoặc chỉ hiển thị name/ext
            self.tree.insert("", tk.END, text=row[0], values=(row[1], row[2], row[3]))

    def on_select(self, event):
        sel = self.tree.selection()
        if sel:
            item = self.tree.item(sel[0])
            name = item['text']
            # values trong treeview lưu: (ext, compile, run)
            vals = item['values'] 
            
            self.clear_form(keep_selection=True)
            
            self.ent_name.insert(0, name)
            # Lưu ý: Treeview đôi khi convert value sang string nếu có khoảng trắng, cần cẩn thận
            if len(vals) >= 1: self.ent_ext.insert(0, vals[0])
            if len(vals) >= 2: self.ent_comp.insert(0, vals[1])
            if len(vals) >= 3: self.ent_run.insert(0, vals[2])

    def save_lang(self):
        name = self.ent_name.get().strip()
        ext = self.ent_ext.get().strip()
        comp = self.ent_comp.get().strip()
        run = self.ent_run.get().strip()

        if not name or not ext or not run:
            messagebox.showerror("Thiếu thông tin", "Tên, Đuôi file và Lệnh chạy là bắt buộc!")
            return

        # Lưu vào DB
        database.save_language(name, ext, comp, run)
        
        messagebox.showinfo("Thành công", f"Đã lưu cấu hình ngôn ngữ: {name}")
        self.load_list()
        self.clear_form()
        
        # Cập nhật Combobox bên tab Submit
        if self.submit_tab:
            self.submit_tab.update_lang_list()

    def delete_lang(self):
        name = self.ent_name.get().strip()
        if not name:
            return

        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa ngôn ngữ '{name}' không?"):
            database.delete_language(name)
            self.load_list()
            self.clear_form()
            
            if self.submit_tab:
                self.submit_tab.update_lang_list()

    def clear_form(self, keep_selection=False):
        self.ent_name.delete(0, tk.END)
        self.ent_ext.delete(0, tk.END)
        self.ent_comp.delete(0, tk.END)
        self.ent_run.delete(0, tk.END)
        
        if not keep_selection and self.tree.selection():
            self.tree.selection_remove(self.tree.selection())