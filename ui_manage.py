import tkinter as tk
from tkinter import ttk
import database
# Import file logic
import manage_handlers 

class ManageTab:
    def __init__(self, notebook, root, submit_tab_ref):
        self.root = root
        self.submit_tab = submit_tab_ref # Để refresh combobox bên tab nộp bài
        self.notebook = notebook         # Để chuyển tab khi Rejudge
        
        self.frame = ttk.Frame(notebook)
        notebook.add(self.frame, text="Quản lý đề")
        
        # Khởi tạo Logic Handler
        self.logic = manage_handlers.ManageHandlers(self)
        
        self.setup_ui()

    def setup_ui(self):
        self.frame.columnconfigure(0, weight=1)
        self.frame.columnconfigure(1, weight=3)
        self.frame.rowconfigure(0, weight=1)
        
        # === CỘT TRÁI: FORM NHẬP LIỆU ===
        left_panel = ttk.Frame(self.frame)
        left_panel.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)
        
        # 1. Thông tin cơ bản
        info_frame = ttk.LabelFrame(left_panel, text="Thông tin bài tập")
        info_frame.pack(fill='x', pady=5)
        
        ttk.Label(info_frame, text="Mã bài (ID):").pack(pady=(5, 0), anchor='w', padx=5)
        self.ent_prob_id = ttk.Entry(info_frame)
        self.ent_prob_id.pack(pady=5, fill='x', padx=5)
        
        tl_ml_frame = ttk.Frame(info_frame)
        tl_ml_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(tl_ml_frame, text="Time(s):").pack(side='left')
        self.ent_tl = ttk.Entry(tl_ml_frame, width=8)
        self.ent_tl.insert(0, "1.0")
        self.ent_tl.pack(side='left', padx=5)
        
        ttk.Label(tl_ml_frame, text="Mem(MB):").pack(side='left')
        self.ent_ml = ttk.Entry(tl_ml_frame, width=8)
        self.ent_ml.insert(0, "256")
        self.ent_ml.pack(side='left', padx=5)
        
        # Chế độ chấm
        ttk.Label(info_frame, text="Chế độ chấm:").pack(pady=(5, 0), anchor='w', padx=5)
        self.var_mode = tk.StringVar(value="ICPC")
        mode_frame = ttk.Frame(info_frame)
        mode_frame.pack(pady=5, anchor='w', padx=5)
        ttk.Radiobutton(mode_frame, text="ICPC", variable=self.var_mode, value="ICPC").pack(anchor='w')
        ttk.Radiobutton(mode_frame, text="OI (Partial Score)", variable=self.var_mode, value="OI").pack(anchor='w')
        ttk.Radiobutton(mode_frame, text="IOI (Batch/Subtask)", variable=self.var_mode, value="IOI").pack(anchor='w')
        
        # Checker
        ttk.Label(info_frame, text="Checker (Tùy chọn):").pack(pady=(5, 0), anchor='w', padx=5)
        chk_frame = ttk.Frame(info_frame)
        chk_frame.pack(fill='x', padx=5, pady=2)
        
        self.ent_checker = ttk.Entry(chk_frame)
        self.ent_checker.pack(side='left', fill='x', expand=True)
        ttk.Button(chk_frame, text="...", width=3, command=self.logic.browse_checker).pack(side='left', padx=(2,0))

        # 2. Các nút tác vụ
        action_frame = ttk.LabelFrame(left_panel, text="Tác vụ")
        action_frame.pack(fill='x', pady=5)
        
        ttk.Button(action_frame, text="LƯU / CẬP NHẬT", command=self.logic.save_problem).pack(fill='x', padx=5, pady=2)
        
        # Import / Export Package
        pack_frame = ttk.Frame(action_frame)
        pack_frame.pack(fill='x', padx=5, pady=2)
        ttk.Button(pack_frame, text="Export (.zip)", command=self.logic.do_export).pack(side='left', fill='x', expand=True, padx=1)
        ttk.Button(pack_frame, text="Import (.zip)", command=self.logic.do_import).pack(side='left', fill='x', expand=True, padx=1)

        ttk.Separator(action_frame, orient='horizontal').pack(fill='x', pady=5)

        # Cấu hình nâng cao
        cfg_frame = ttk.Frame(action_frame)
        cfg_frame.pack(fill='x', padx=5, pady=2)
        ttk.Button(cfg_frame, text="Trọng số (OI)", command=self.logic.open_weight_config).pack(side='left', fill='x', expand=True, padx=1)
        ttk.Button(cfg_frame, text="Batch (IOI)", command=self.logic.open_batch_config).pack(side='left', fill='x', expand=True, padx=1)
        
        ttk.Separator(action_frame, orient='horizontal').pack(fill='x', pady=5)
        
        # Test folder
        ttk.Button(action_frame, text="Import Test Folder", command=self.logic.import_tests).pack(fill='x', padx=5, pady=2)
        ttk.Button(action_frame, text="Mở thư mục Test", command=lambda: self.logic.open_problem_folder("problems")).pack(fill='x', padx=5, pady=2)
        ttk.Button(action_frame, text="Nhập lại (Clear)", command=self.logic.clear_form).pack(fill='x', padx=5, pady=2)
        
        ttk.Separator(action_frame, orient='horizontal').pack(fill='x', pady=5)
        
        ttk.Button(action_frame, text="XÓA BÀI TẬP", command=self.logic.delete_problem).pack(fill='x', padx=5, pady=2)
        
        # Nút Rejudge
        rejudge_frame = ttk.LabelFrame(left_panel, text="Chấm lại")
        rejudge_frame.pack(fill='x', pady=5)
        ttk.Button(rejudge_frame, text="REJUDGE ALL SUBMISSIONS", command=self.logic.rejudge_all).pack(fill='x', padx=5, pady=5)

        # === CỘT PHẢI: DANH SÁCH BÀI TẬP ===
        right_panel = ttk.LabelFrame(self.frame, text="Danh sách bài tập hiện có")
        right_panel.grid(row=0, column=1, sticky='nsew', padx=5, pady=5)
        
        cols = ("ID", "TL", "ML", "Mode", "Checker")
        self.tree = ttk.Treeview(right_panel, columns=cols, show='headings')
        
        self.tree.heading("ID", text="Mã bài"); self.tree.column("ID", width=80)
        self.tree.heading("TL", text="Time"); self.tree.column("TL", width=50)
        self.tree.heading("ML", text="Mem"); self.tree.column("ML", width=50)
        self.tree.heading("Mode", text="Mode"); self.tree.column("Mode", width=50)
        self.tree.heading("Checker", text="Checker Path"); self.tree.column("Checker", width=150)
        
        vsb = ttk.Scrollbar(right_panel, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        
        self.tree.pack(side='left', fill='both', expand=True)
        vsb.pack(side='right', fill='y')
        
        self.tree.bind('<<TreeviewSelect>>', self.logic.on_tree_select)
        self.load_list()

    def load_list(self):
        # Xóa cũ
        for i in self.tree.get_children(): self.tree.delete(i)
        # Load mới từ DB
        for row in database.get_all_problems_full():
            # Row: (id, time, mode, checker, memory)
            pid = row[0]
            tl = row[1]
            mode = row[2]
            chk = row[3]
            ml = row[4] if len(row) > 4 else 256.0
            
            self.tree.insert("", tk.END, values=(pid, tl, ml, mode, chk))