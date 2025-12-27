import tkinter as tk
from tkinter import ttk

# Import Database để khởi tạo
import database

# Import các giao diện thành phần
from ui_submit import SubmitTab
from ui_manage import ManageTab
from ui_history import HistoryTab
from ui_settings import SettingsTab
import threading

class SimpleJudgeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Simple Judge System - Ultimate Edition")
        self.root.geometry("1100x700")
        
        # Biến điều khiển dừng thread toàn cục
        self.stop_event = threading.Event()
        
        # Khởi tạo CSDL
        database.init_db()
        
        # Notebook (Tab container)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=5, pady=5)
        
        # --- KHỞI TẠO CÁC TAB ---
        
        # 1. Tab Submit (Chấm bài)
        self.tab_submit = SubmitTab(self.notebook, self.root, self.stop_event)
        
        # 2. Tab Manage (Quản lý đề)
        # Cần tham chiếu tab_submit để cập nhật danh sách bài tập/rejudge
        self.tab_manage = ManageTab(self.notebook, self.root, self.tab_submit)
        
        # 3. Tab History (Lịch sử)
        # Cần tham chiếu notebook để chuyển tab, tab_submit để rejudge
        self.tab_history = HistoryTab(self.notebook, self.root, self.notebook, self.tab_submit)
        
        # 4. Tab Settings (Cấu hình ngôn ngữ)
        # Cần tham chiếu tab_submit để cập nhật danh sách ngôn ngữ
        self.tab_settings = SettingsTab(self.notebook, self.root, self.tab_submit)

        # Đăng ký sự kiện chuyển tab (để refresh History khi người dùng bấm vào)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    def on_tab_changed(self, event):
        # Index 2 là Tab History
        if self.notebook.index("current") == 2:
            self.tab_history.refresh()

if __name__ == "__main__":
    # Điểm khởi chạy chương trình
    root = tk.Tk()
    
    # Cấu hình style (Tùy chọn)
    style = ttk.Style()
    style.theme_use('clam') # Giao diện trông hiện đại hơn default
    
    app = SimpleJudgeApp(root)
    root.mainloop()