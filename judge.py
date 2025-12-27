import os
import shutil
import database
import judge_setup
import judge_runner

def run_judge(prob_id, original_file_path, time_limit, mode, checker_path, lang_config, log_callback, stop_event):
    """
    Hàm entry point để chấm bài.
    """
    # 1. Lấy thông tin Memory Limit từ DB
    row = database.get_problem_info(prob_id)
    memory_limit_mb = row[3] if row and len(row) > 3 and row[3] else 256.0
    
    # 2. Setup môi trường (Sandbox & Compile)
    sandbox_dir = None
    try:
        sandbox_dir, file_path = judge_setup.prepare_sandbox(prob_id, original_file_path)
        log_callback(f"Sandbox created: {sandbox_dir}", "info")
        
        # Biên dịch code thí sinh
        exe_path, success, compile_log = judge_setup.compile_submission(sandbox_dir, file_path, lang_config, log_callback)
        
        if compile_log.strip(): 
            log_callback(compile_log, "ANSI_LOG")
            
        if not success:
            log_callback("Lỗi biên dịch!", "CE")
            return "Compilation Error", 0, compile_log, []
        
        # Chuẩn bị Checker
        checker_exe = judge_setup.prepare_checker(checker_path)

        # 3. Chạy vòng lặp test (Runner)
        # Lấy template cmd run từ lang_config
        run_cmd_tpl = lang_config[2] 
        
        final_status, final_score, final_info, details = judge_runner.run_tests(
            prob_id, file_path, exe_path, run_cmd_tpl,
            time_limit, memory_limit_mb, mode, checker_exe,
            sandbox_dir, log_callback, stop_event
        )
        
        return final_status, final_score, final_info, details

    except Exception as e:
        log_callback(f"Critical System Error: {str(e)}", "error")
        return "System Error", 0, str(e), []
        
    finally:
        # 4. Dọn dẹp
        judge_setup.cleanup_sandbox(sandbox_dir)
        # Xóa file checker exe nếu nó là file tạm (tùy vào cài đặt của prepare_checker)
        # Ở phiên bản này checker nằm ngoài sandbox nên ta không xóa, hoặc xóa nếu muốn.
        # Nếu muốn xóa:
        # if checker_exe and os.path.exists(checker_exe): try: os.remove(checker_exe); except: pass