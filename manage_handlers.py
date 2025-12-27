import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import os
import shutil
import subprocess
import database
import manage_weights
import manage_batches
import problem_packager # Module đóng gói zip đã tạo ở bước trước

class ManageHandlers:
    def __init__(self, ui_instance):
        """
        ui_instance: Là tham chiếu đến class ManageTab bên file ui_manage.py
        để có thể lấy dữ liệu từ các ô nhập liệu (Entry, Combobox...).
        """
        self.ui = ui_instance

    def browse_checker(self):
        # Chọn file checker
        f = filedialog.askopenfilename(filetypes=[("C++ Files", "*.cpp")], parent=self.ui.frame)
        if f: 
            pid = self.ui.ent_prob_id.get().strip()
            if pid:
                # Copy checker vào thư mục bài tập (Portable)
                target_dir = os.path.join("problems", pid)
                if not os.path.exists(target_dir):
                    os.makedirs(target_dir, exist_ok=True)
                
                filename = os.path.basename(f)
                target_path = os.path.join(target_dir, filename)
                try:
                    shutil.copy2(f, target_path)
                    # Lưu đường dẫn tương đối
                    rel_path = os.path.join("problems", pid, filename)
                    self.ui.ent_checker.delete(0, tk.END)
                    self.ui.ent_checker.insert(0, rel_path)
                    messagebox.showinfo("Checker", f"Đã copy checker vào: {rel_path}")
                except Exception as e:
                    messagebox.showerror("Lỗi Copy", str(e))
            else:
                # Nếu chưa có ID bài, chỉ hiện đường dẫn tuyệt đối tạm thời
                self.ui.ent_checker.delete(0, tk.END)
                self.ui.ent_checker.insert(0, f)
                messagebox.showwarning("Lưu ý", "Hãy nhập Mã bài (ID) và Lưu trước để checker được copy vào đúng thư mục dự án.")

    def on_tree_select(self, event):
        sel = self.ui.tree.selection()
        if sel:
            vals = self.ui.tree.item(sel[0])['values']
            # vals: (ID, TL, ML, Mode, Checker)
            self.ui.ent_prob_id.delete(0, tk.END); self.ui.ent_prob_id.insert(0, vals[0])
            self.ui.ent_tl.delete(0, tk.END); self.ui.ent_tl.insert(0, vals[1])
            self.ui.ent_ml.delete(0, tk.END); self.ui.ent_ml.insert(0, vals[2])
            self.ui.var_mode.set(vals[3])
            
            self.ui.ent_checker.delete(0, tk.END)
            if vals[4] and vals[4] != 'None': 
                self.ui.ent_checker.insert(0, vals[4])

    def clear_form(self):
        self.ui.ent_prob_id.delete(0, tk.END)
        self.ui.ent_tl.delete(0, tk.END); self.ui.ent_tl.insert(0, "1.0")
        self.ui.ent_ml.delete(0, tk.END); self.ui.ent_ml.insert(0, "256")
        self.ui.ent_checker.delete(0, tk.END)
        self.ui.var_mode.set("ICPC")
        if self.ui.tree.selection():
            self.ui.tree.selection_remove(self.ui.tree.selection())

    def save_problem(self):
        pid = self.ui.ent_prob_id.get().strip()
        if not pid:
            messagebox.showerror("Lỗi", "Mã bài (ID) không được để trống.")
            return

        try:
            tl = float(self.ui.ent_tl.get())
            ml = float(self.ui.ent_ml.get())
        except ValueError:
            messagebox.showerror("Lỗi", "Time Limit và Memory Limit phải là số.")
            return
            
        mode = self.ui.var_mode.get()
        chk = self.ui.ent_checker.get().strip()
        
        # Tạo thư mục nếu chưa có
        os.makedirs(os.path.join("problems", pid, "tests"), exist_ok=True)
        
        # Lưu vào DB
        database.add_problem(pid, tl, mode, chk, ml)
        
        messagebox.showinfo("Thành công", f"Đã lưu bài tập: {pid}")
        self.refresh_all()

    def delete_problem(self):
        pid = self.ui.ent_prob_id.get()
        if not pid: return
        
        if messagebox.askyesno("Cảnh báo", f"Bạn có chắc muốn xóa bài '{pid}' và toàn bộ dữ liệu liên quan không?"):
            database.delete_problem(pid)
            try:
                shutil.rmtree(os.path.join("problems", pid))
            except: pass
            
            messagebox.showinfo("Đã xóa", f"Đã xóa bài {pid}")
            self.refresh_all()

    def refresh_all(self):
        self.ui.load_list()
        self.clear_form()
        # Cập nhật danh sách bên Tab Nộp bài (thông qua tham chiếu submit_tab)
        self.ui.submit_tab.cb_prob['values'] = database.get_all_problems()

    def open_weight_config(self):
        pid = self.ui.ent_prob_id.get()
        if not pid:
            messagebox.showerror("Lỗi", "Vui lòng chọn một bài tập trước.")
            return
        manage_weights.WeightConfigWindow(self.ui.root, pid)

    def open_batch_config(self):
        pid = self.ui.ent_prob_id.get()
        if not pid:
            messagebox.showerror("Lỗi", "Vui lòng chọn một bài tập trước.")
            return
        manage_batches.BatchConfigWindow(self.ui.root, pid)

    def import_tests(self):
        pid = self.ui.ent_prob_id.get()
        if not pid:
            messagebox.showerror("Lỗi", "Vui lòng nhập Mã bài trước khi import.")
            return
            
        folder_selected = filedialog.askdirectory(title="Chọn thư mục chứa test case")
        if folder_selected:
            dest_dir = os.path.join("problems", pid, "tests")
            os.makedirs(dest_dir, exist_ok=True)
            
            count = 0
            try:
                for item in os.listdir(folder_selected):
                    s = os.path.join(folder_selected, item)
                    d = os.path.join(dest_dir, item)
                    if os.path.isdir(s):
                        shutil.copytree(s, d, dirs_exist_ok=True)
                        count += 1
                    elif os.path.isfile(s):
                        shutil.copy2(s, d)
                        count += 1
                
                messagebox.showinfo("Thành công", f"Đã import {count} mục vào bài {pid}.")
            except Exception as e:
                messagebox.showerror("Lỗi Import", str(e))

    def rejudge_all(self):
        pid = self.ui.ent_prob_id.get()
        if not pid:
            messagebox.showerror("Lỗi", "Chọn một bài tập để Rejudge.")
            return
            
        submissions = database.get_submissions_by_prob_id(pid)
        if not submissions:
            messagebox.showinfo("Thông báo", "Bài tập này chưa có bài nộp nào.")
            return
            
        if messagebox.askyesno("Xác nhận", f"Chấm lại toàn bộ {len(submissions)} bài nộp của '{pid}'?"):
            self.ui.notebook.select(0) # Chuyển sang tab Chấm bài
            self.ui.submit_tab.start_batch_rejudge(pid, submissions)

    def open_problem_folder(self, path):
        if not os.path.exists(path):
            os.makedirs(path, exist_ok=True)
        if os.name == 'nt':
            os.startfile(os.path.abspath(path))
        else:
            subprocess.call(['xdg-open', path])

    def do_export(self):
        pid = self.ui.ent_prob_id.get().strip()
        if not pid:
            messagebox.showerror("Lỗi", "Vui lòng chọn bài tập cần đóng gói.")
            return
        
        if not os.path.exists(os.path.join("problems", pid)):
             messagebox.showerror("Lỗi", "Không tìm thấy dữ liệu bài tập.")
             return

        # Đuôi file .sjp
        target_file = filedialog.asksaveasfilename(
            defaultextension=".sjp",
            initialfile=f"{pid}.sjp",
            filetypes=[("Simple Judge Package", "*.sjp"), ("All Files", "*.*")]
        )
        
        if target_file:
            try:
                problem_packager.export_problem(pid, target_file)
                messagebox.showinfo("Thành công", f"Đã xuất package: {target_file}")
            except Exception as e:
                messagebox.showerror("Lỗi Export", str(e))

    # === CẬP NHẬT IMPORT (GHI ĐÈ VÀO BÀI ĐANG CHỌN) ===
    def do_import(self):
        # Yêu cầu người dùng chọn/nhập ID bài tập đích trước
        target_pid = self.ui.ent_prob_id.get().strip()
        if not target_pid:
            messagebox.showwarning("Chú ý", "Vui lòng nhập Mã bài (ID) mới hoặc chọn bài cũ để GHI ĐÈ nội dung import vào.")
            return

        src_file = filedialog.askopenfilename(filetypes=[("Simple Judge Package", "*.sjp")])
        if src_file:
            # Xác nhận ghi đè
            if os.path.exists(os.path.join("problems", target_pid)):
                if not messagebox.askyesno("Cảnh báo Ghi đè", f"Bài tập '{target_pid}' đã tồn tại.\nImport sẽ GHI ĐÈ toàn bộ test và cấu hình cũ.\nBạn có chắc chắn không?"):
                    return

            try:
                problem_packager.import_problem(src_file, target_pid)
                messagebox.showinfo("Thành công", f"Đã import vào bài '{target_pid}'!")
                self.refresh_all()
                
                # Focus vào bài vừa import
                self.ui.ent_prob_id.delete(0, tk.END)
                self.ui.ent_prob_id.insert(0, target_pid)
                        
            except Exception as e:
                messagebox.showerror("Lỗi Import", f"Lỗi:\n{str(e)}")