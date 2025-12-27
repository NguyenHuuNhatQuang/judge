import tkinter as tk
from tkinter import ttk, messagebox
import os
import json
import glob

class WeightConfigWindow:
    def __init__(self, root, prob_id):
        self.root = root
        self.prob_id = prob_id
        
        # Đường dẫn thư mục test và file cấu hình
        self.test_dir = os.path.join("problems", prob_id, "tests")
        self.config_path = os.path.join("problems", prob_id, "weights.json")
        
        self.check_requirements()

    def check_requirements(self):
        if not os.path.exists(self.test_dir):
            messagebox.showerror("Lỗi", f"Bài tập '{self.prob_id}' chưa có thư mục test!")
            return

        self.inputs = sorted(glob.glob(os.path.join(self.test_dir, "**", "*.inp"), recursive=True))
        if not self.inputs:
            messagebox.showinfo("Thông báo", "Không tìm thấy file .inp nào để cấu hình.")
            return
            
        self.show_window()

    def show_window(self):
        # Tạo cửa sổ Popup
        self.top = tk.Toplevel(self.root)
        self.top.title(f"Cấu hình điểm: {self.prob_id}")
        self.top.geometry("650x500")
        
        # Load cấu hình cũ
        current_weights = {}
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f: 
                    current_weights = json.load(f)
            except: pass

        # --- KHU VỰC DANH SÁCH (SCROLLABLE) ---
        container = ttk.Frame(self.top)
        container.pack(fill='both', expand=True, padx=10, pady=10)
        
        canvas = tk.Canvas(container)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        
        self.scrollable_frame = ttk.Frame(canvas)
        self.scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # --- TIÊU ĐỀ CỘT ---
        ttk.Label(self.scrollable_frame, text="STT", font=("Arial", 9, "bold")).grid(row=0, column=0, padx=5, pady=5)
        ttk.Label(self.scrollable_frame, text="Tên Test Case", font=("Arial", 9, "bold")).grid(row=0, column=1, padx=5, pady=5, sticky='w')
        ttk.Label(self.scrollable_frame, text="Trọng số (Điểm)", font=("Arial", 9, "bold")).grid(row=0, column=2, padx=5, pady=5)

        self.entries = {} # Lưu tham chiếu các ô nhập liệu

        for idx, inp in enumerate(self.inputs):
            # Lấy tên test tương đối (VD: sub1/test01)
            test_name = os.path.relpath(inp, self.test_dir).replace(".inp", "")
            
            ttk.Label(self.scrollable_frame, text=str(idx+1)).grid(row=idx+1, column=0, padx=5, pady=2)
            ttk.Label(self.scrollable_frame, text=test_name).grid(row=idx+1, column=1, padx=5, pady=2, sticky='w')
            
            entry = ttk.Entry(self.scrollable_frame, width=15)
            # Mặc định là 1.0 nếu chưa có cấu hình
            val = current_weights.get(test_name, "1.0")
            entry.insert(0, str(val))
            entry.grid(row=idx+1, column=2, padx=5, pady=2)
            
            self.entries[test_name] = entry

        # --- KHU VỰC BUTTON ---
        btn_frame = ttk.Frame(self.top)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Đặt tất cả = 1.0", command=self.set_all_one).pack(side='left')
        ttk.Button(btn_frame, text="LƯU CẤU HÌNH", command=self.save).pack(side='right')

    def set_all_one(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)
            entry.insert(0, "1.0")

    def save(self):
        data = {}
        try:
            for name, entry in self.entries.items():
                val_str = entry.get().strip()
                if not val_str: val_str = "0"
                val = float(val_str)
                data[name] = val
            
            # Ghi file JSON
            with open(self.config_path, "w") as f:
                json.dump(data, f, indent=4)
            
            messagebox.showinfo("Thành công", f"Đã lưu trọng số cho {len(data)} test!")
            self.top.destroy()
            
        except ValueError:
            messagebox.showerror("Lỗi nhập liệu", "Vui lòng chỉ nhập số thực (VD: 1.0, 0.5)")
        except Exception as e:
            messagebox.showerror("Lỗi hệ thống", str(e))