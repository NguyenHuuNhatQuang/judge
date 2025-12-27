import threading
import queue
import time
import os
import database
import utils
import judge

submission_queue = queue.Queue()
is_worker_running = False
current_task_info = None

def start_queue_worker(log_func_ref):
    global is_worker_running
    if is_worker_running: return
    is_worker_running = True
    t = threading.Thread(target=_worker_loop, args=(log_func_ref,), daemon=True)
    t.start()

def _worker_loop(log_callback):
    global current_task_info
    while True:
        try:
            task = submission_queue.get()
            prob_id, file_path, lang_config, rejudge_id, done_callback = task
            
            task_type = f"Rejudge #{rejudge_id}" if rejudge_id else "New Sub"
            current_task_info = f"[{task_type}] {prob_id}"

            # --- SỬA LỖI 1 & 2: LẤY THÔNG TIN BÀI TẬP TỪ DB ---
            prob_info = database.get_problem_info(prob_id)
            
            # Mặc định nếu không tìm thấy bài tập
            time_limit = 1.0
            mode = "ICPC"
            checker_path = None
            
            if prob_info:
                # prob_info: (id, time, mode, checker, memory)
                time_limit = float(prob_info[1])
                mode = prob_info[2]
                checker_path = prob_info[3]
                # Lưu ý: check checker_path có phải None string không
                if checker_path == 'None' or checker_path == '': 
                    checker_path = None
            else:
                log_callback(f"[QUEUE] Cảnh báo: Không tìm thấy cấu hình cho bài '{prob_id}'. Dùng mặc định.", "warning")
            # --------------------------------------------------
            
            # Nếu không phải Rejudge -> Tạo submission mới trong DB
            if rejudge_id is None:
                rejudge_id = database.add_submission(prob_id, file_path, "Judging...")
            else:
                database.update_submission_status(rejudge_id, "Rejudging...", 0.0)

            # --- GỬI TÍN HIỆU XÓA LOG UI ---
            log_callback("", "CLEAR") 
            # -------------------------------

            log_callback(f"[QUEUE] Bắt đầu chấm bài #{rejudge_id} (Bài: {prob_id})...", "info")
                        
            dummy_stop = threading.Event() 
            
            try:
                # Gọi Judge với thông tin ĐÚNG
                status, score, feedback, details = judge.run_judge(
                    prob_id, 
                    file_path, 
                    time_limit, 
                    mode,          # <-- Đã truyền đúng Mode
                    checker_path,  # <-- Đã truyền đúng Checker
                    lang_config,
                    log_callback, 
                    dummy_stop
                )
                
                database.update_submission(rejudge_id, status, score, feedback)
                database.save_test_details(rejudge_id, details)
                
                log_callback(f"[QUEUE] Hoàn tất bài #{rejudge_id}: {status} ({score})", "AC" if status=="Accepted" else "info")

            except Exception as e:
                err = f"Queue Worker Error: {str(e)}"
                log_callback(err, "error")
                database.update_submission(rejudge_id, "System Error", 0.0, err)

            if done_callback:
                try: done_callback()
                except: pass
                
            submission_queue.task_done()
            current_task_info = None 
            
        except Exception as e:
            print(f"Critical Queue Error: {e}")
            time.sleep(1)

def add_to_queue(prob_id, file_path, lang_config, rejudge_id=None, done_callback=None):
    submission_queue.put((prob_id, file_path, lang_config, rejudge_id, done_callback))
    return submission_queue.qsize()

def get_queue_status_list():
    status_list = []
    if current_task_info:
        status_list.append(("Running", current_task_info))
    pending_tasks = list(submission_queue.queue)
    for i, task in enumerate(pending_tasks):
        prob_id = task[0]
        rejudge_id = task[3]
        lbl = f"Rejudge #{rejudge_id}" if rejudge_id else "New Submission"
        status_list.append((f"Wait #{i+1}", f"[{lbl}] {prob_id}"))
    return status_list