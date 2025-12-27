import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import os
import traceback
import database
import utils
import judge_commons

class CodeViewerWindow:
    def __init__(self, root, sub_id):
        self.root = root
        self.sub_id = sub_id
        self.show()

    def show(self):
        row = database.get_submission_by_id(self.sub_id)
        # row: id, prob_id, file_path, status, score, timestamp, feedback
        # Lưu ý: thứ tự cột phụ thuộc vào câu SELECT trong get_submission_by_id
        # Trong database.py: SELECT * FROM submissions WHERE id=?
        # Cấu trúc bảng: id(0), prob_id(1), file_path(2), status(3), score(4), timestamp(5), feedback(6)
        
        if row:
            file_path = row[2] # Cột file_path
            
            # --- SỬA LỖI ĐƯỜNG DẪN ---
            if not os.path.exists(file_path):
                # Thử tìm theo đường dẫn tuyệt đối dựa trên thư mục hiện tại
                abs_path = os.path.abspath(file_path)
                if os.path.exists(abs_path):
                    file_path = abs_path
                else:
                    # Thử tìm trong thư mục submissions mặc định nếu đường dẫn lưu là tương đối
                    # Giả sử cấu trúc là submissions/<prob_id>/<filename>
                    possible_path = os.path.join(os.getcwd(), file_path)
                    if os.path.exists(possible_path):
                        file_path = possible_path
            # -------------------------

            if os.path.exists(file_path):
                top = tk.Toplevel(self.root)
                top.title(f"Code #{self.sub_id} - {os.path.basename(file_path)}")
                top.geometry("800x600")
                
                txt = scrolledtext.ScrolledText(top, font=("Consolas", 11))
                txt.pack(fill='both', expand=True)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f: 
                        txt.insert(tk.END, f.read())
                except: 
                    txt.insert(tk.END, "Error reading file content.")
                    
                txt.config(state='disabled')
            else:
                messagebox.showerror("Lỗi", f"Không tìm thấy file code gốc tại:\n{file_path}")
        else:
            messagebox.showerror("Lỗi", "Không tìm thấy dữ liệu bài nộp trong DB.")

# ... (Phần SubmissionDetailsWindow giữ nguyên) ...
class SubmissionDetailsWindow:
    # ... (Giữ nguyên code cũ) ...
    def __init__(self, root, sub_id, prob_id, status):
        self.root = root
        self.sub_id = sub_id
        self.prob_id = str(prob_id)
        self.status = status
        self.show()

    def show(self):
        try:
            top = tk.Toplevel(self.root)
            top.title(f"Chi tiết bài nộp #{self.sub_id}")
            top.geometry("1100x700")
            
            if "Compilation" in self.status or self.status == "CE":
                self.show_ce_log(top)
                return

            details = database.get_submission_details(self.sub_id)
            prob_info = database.get_problem_info(self.prob_id)
            mode = prob_info[2] if prob_info else "ICPC" # row[2] là mode
            is_ioi = (mode == "IOI")
            
            test_map = {}
            batch_config = {}
            if is_ioi:
                try:
                    _, batch_config, test_map = judge_commons.load_ioi_batch_config(self.prob_id)
                except: pass

            self.show_summary(top, details, mode, self.status)

            if is_ioi and batch_config:
                self.show_batch_summary(top, details, batch_config, test_map)

            self.show_test_list(top, details, is_ioi, test_map)

        except Exception as e:
            messagebox.showerror("Lỗi hiển thị", f"Đã xảy ra lỗi:\n{traceback.format_exc()}")
            
    # ... (Các hàm show_ce_log, show_summary... Copy lại từ phiên bản trước) ...
    def show_ce_log(self, top):
        lbl = ttk.Label(top, text="LOG BIÊN DỊCH:", font=("Arial", 10, "bold"))
        lbl.pack(pady=5, anchor='w', padx=10)
        txt = scrolledtext.ScrolledText(top, font=("Consolas", 10), bg="#1e1e1e", fg="#d4d4d4")
        txt.pack(fill='both', expand=True, padx=10, pady=10)
        conn = database.sqlite3.connect(database.DB_FILE)
        c = conn.cursor()
        c.execute("SELECT feedback FROM submissions WHERE id=?", (self.sub_id,))
        res = c.fetchone()
        feedback = res[0] if res else ""
        conn.close()
        if feedback: utils.insert_ansi_text(txt, feedback)
        else: txt.insert(tk.END, "Không có nội dung log.")

    def show_summary(self, top, details, mode, status):
        max_time = 0.0; max_mem = 0.0
        for r in details:
            t = r[2] if r[2] else 0.0; m = r[4] if len(r) > 4 and r[4] else 0.0
            max_time = max(max_time, t); max_mem = max(max_mem, m)
        summary_frame = ttk.LabelFrame(top, text="Thông tin chung")
        summary_frame.pack(fill='x', padx=10, pady=5)
        res_text = f"Mode: {mode} | Trạng thái: {status} | Max Time: {max_time:.3f}s | Max Mem: {max_mem:.2f}MB"
        color = "#4CAF50"
        if status in ["WA", "TLE", "MLE", "RTE"]: color = "#F44336"
        elif "Partial" in status: color = "#9E9D24"
        ttk.Label(summary_frame, text=res_text, font=("Arial", 11, "bold"), foreground=color).pack(padx=10, pady=10)

    def show_batch_summary(self, top, details, batch_config, test_map):
        batch_summary_frame = ttk.LabelFrame(top, text="Tổng kết Subtask (IOI)")
        batch_summary_frame.pack(fill='x', padx=10, pady=5)
        batch_scores = {b: [] for b in batch_config}
        batch_verdicts = {b: [] for b in batch_config} # Thêm dòng này để fix lỗi biến batch_verdicts chưa khởi tạo
        
        for r in details:
            test_name = r[0]; test_status = r[1]
            bname = test_map.get(test_name)
            if bname and bname in batch_scores:
                frac = 0.0
                if test_status == "AC": frac = 1.0
                elif test_status == "Skipped": frac = 0.0
                if "[Pts:" in r[3]:
                    try:
                        import re
                        match = re.search(r"\[Pts: ([0-9\.]+)/([0-9\.]+)\]", r[3])
                        if match: 
                            p = float(match.group(1)); w = float(match.group(2))
                            if w > 0: frac = p/w
                    except: pass
                batch_scores[bname].append(frac)
                batch_verdicts[bname].append(test_status)

        cols_batch = ("Subtask", "Status", "Score")
        tree_batch = ttk.Treeview(batch_summary_frame, columns=cols_batch, show='headings', height=len(batch_config))
        tree_batch.heading("Subtask", text="Subtask Name"); tree_batch.column("Subtask", width=150)
        tree_batch.heading("Status", text="Verdict"); tree_batch.column("Status", width=100, anchor='center')
        tree_batch.heading("Score", text="Score / Max"); tree_batch.column("Score", width=100, anchor='center')
        tree_batch.pack(fill='x', padx=5, pady=5)
        
        for bname, max_pts in batch_config.items():
            fracs = batch_scores.get(bname, [])
            verdicts = batch_verdicts.get(bname, [])
            if not fracs: min_f = 0.0; final_verdict = "Skipped"
            else:
                min_f = min(fracs)
                if min_f == 1.0: final_verdict = "AC"
                else:
                    prio = ["TLE", "MLE", "RTE", "WA"]
                    found_err = "WA"
                    has_err = False
                    for err in prio:
                        if err in verdicts: found_err = err; has_err = True; break
                    if not has_err and min_f > 0: final_verdict = "Partial"
                    else: final_verdict = found_err
            
            real_score = min_f * max_pts
            tree_batch.insert("", tk.END, values=(bname, final_verdict, f"{real_score:g} / {max_pts:g}"))
            tag = ''
            if final_verdict == "AC": tag='ac'
            elif final_verdict in ["WA", "TLE", "MLE", "RTE"]: tag='wa'
            elif final_verdict == "Partial": tag='partial'
            if tag:
                if tag == 'ac': tree_batch.tag_configure('ac', background='#C8E6C9')
                elif tag == 'wa': tree_batch.tag_configure('wa', background='#FFCDD2')
                elif tag == 'partial': tree_batch.tag_configure('partial', background='#FFF9C4')
                tree_batch.item(tree_batch.get_children()[-1], tags=(tag,))

    def show_test_list(self, top, details, is_ioi, test_map):
        list_frame = ttk.LabelFrame(top, text="Chi tiết Test Case")
        list_frame.pack(fill='both', expand=True, padx=10, pady=5)
        cols = ["Test"]
        if is_ioi: cols.append("Batch")
        cols.extend(["Status", "Pts", "Time", "Memory", "Feedback"])
        tree = ttk.Treeview(list_frame, columns=cols, show='headings')
        tree.heading("Test", text="Test Name"); tree.column("Test", width=150)
        if is_ioi: tree.heading("Batch", text="Subtask"); tree.column("Batch", width=80, anchor='center')
        tree.heading("Status", text="Status"); tree.column("Status", width=80)
        tree.heading("Pts", text="Frac"); tree.column("Pts", width=60, anchor='center')
        tree.heading("Time", text="Time (s)"); tree.column("Time", width=70, anchor='center')
        tree.heading("Memory", text="Mem (MB)"); tree.column("Memory", width=80, anchor='center')
        tree.heading("Feedback", text="Feedback"); tree.column("Feedback", width=400)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=tree.yview)
        scrollbar.place(relx=1.0, rely=0.0, relheight=1.0, anchor='ne')
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(fill='both', expand=True, padx=5, pady=5)
        for r in details:
            test_name = r[0]; status_val = r[1]
            score_display = "0.0"
            if status_val == "AC": score_display = "1.0"
            elif status_val == "Skipped": score_display = "-"
            if "[Pts:" in r[3]:
                    try:
                        import re
                        match = re.search(r"\[Pts: ([0-9\.]+)/([0-9\.]+)\]", r[3])
                        if match: 
                            p = float(match.group(1)); w = float(match.group(2))
                            if w > 0: score_display = f"{p/w:.2f}"
                    except: pass
            row_vals = [test_name]
            if is_ioi: row_vals.append(test_map.get(test_name, "--"))
            mem_val = r[4] if len(r)>4 and r[4] else 0.0
            row_vals.extend([status_val, score_display, f"{r[2]:.3f}", f"{mem_val:.2f}", r[3]])
            tree.insert("", tk.END, values=tuple(row_vals))
            last = tree.get_children()[-1]
            if status_val not in ["AC", "Skipped"] and "Partial" not in status_val:
                tree.tag_configure('err', foreground='red')
                tree.item(last, tags=('err',))
            elif status_val == "Skipped":
                tree.tag_configure('skip', foreground='gray')
                tree.item(last, tags=('skip',))