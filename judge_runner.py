import os
import sys
import shlex
import executor
import verifier
import judge_commons

def run_tests(prob_id, file_path, exe_path, run_cmd_tpl, 
              time_limit, memory_limit_mb, mode, checker_exe, 
              sandbox_dir, log_callback, stop_event):
    
    # 1. Load Config
    batch_info = {}
    test_map = {}
    inputs = []
    test_weights = []
    total_weight_possible = 0.0

    if mode == "IOI":
        inputs, batch_info, test_map = judge_commons.load_ioi_batch_config(prob_id)
        total_weight_possible = sum(batch_info.values())
        if not batch_info: log_callback("Cảnh báo: IOI Mode thiếu batch config!", "warning")
    else:
        inputs, test_weights, total_weight_possible = judge_commons.load_test_config(prob_id)

    if not inputs: return "Config Error", 0.0, "No tests found", []

    # 2. Chuẩn bị lệnh chạy (SỬA LỖI TẠI ĐÂY)
    final_run_tpl = run_cmd_tpl
    if "python" in run_cmd_tpl.lower():
        final_run_tpl = run_cmd_tpl.replace("python", f'"{sys.executable}"')

    # Dùng TÊN FILE cho {src} (vì chạy trong sandbox)
    # Dùng ĐƯỜNG DẪN TUYỆT ĐỐI cho {exe} (để chắc chắn tìm thấy file)
    src_name = os.path.basename(file_path)
    abs_exe_path = os.path.abspath(exe_path) 
    
    run_cmd_str = final_run_tpl.replace("{src}", f'"{src_name}"').replace("{exe}", f'"{abs_exe_path}"')
    run_args = shlex.split(run_cmd_str)
    
    TEMP_OUT = os.path.join(sandbox_dir, "user_output.tmp")

    # 3. Vars
    passed = 0; total_earned_points = 0.0
    final_status = "Accepted"
    details_list = []
    max_time = 0.0; max_mem = 0.0
    batch_results = {k: [] for k in batch_info}
    failed_batches = set()

    log_callback(f"Bắt đầu chấm {len(inputs)} test (Mode: {mode})...", "info")

    iterator = []
    if mode == "IOI":
        for inp in inputs: iterator.append((inp, 0.0))
    else:
        iterator = test_weights

    # 4. Loop
    for inp, weight in iterator:
        if stop_event.is_set():
            log_callback(">>> DỪNG CHẤM <<<", "Stopped"); final_status = "Stopped"; break

        test_dir = judge_commons.get_problem_test_dir(prob_id)
        test_name = os.path.relpath(inp, test_dir).replace(".inp", "").replace("\\", "/")
        out_expected = inp[:-4] + ".out"

        # Skip logic (IOI)
        batch_name = ""
        if mode == "IOI":
            batch_name = test_map.get(test_name, "")
            if batch_name in failed_batches:
                _log_skip(log_callback, batch_name, test_name)
                details_list.append(_create_detail(test_name, "Skipped", 0, "Batch Failed", 0, 0, 0))
                if batch_name in batch_results: batch_results[batch_name].append(0.0)
                continue

        status = "Judging"; dur = 0; mem = 0; fb = ""; frac = 0.0
        
        for attempt in range(1, 3):
            # Truyền working_dir=sandbox_dir để file input/output được tạo trong đó
            status, dur, mem, code = executor.run_process_with_monitor(
                run_args, inp, TEMP_OUT, time_limit, memory_limit_mb, 
                working_dir=sandbox_dir
            )
            
            if status.startswith("SysErr") or status.startswith("Input Not Found"):
                fb = status; status = "System Error"; break

            if status == "OK":
                status, frac, fb = verifier.verify(inp, TEMP_OUT, out_expected, checker_exe)
            elif status == "RTE": fb = f"Exit code: {code}"
            elif status == "MLE": fb = f"Memory > {memory_limit_mb}MB"
            elif status == "TLE": fb = f"Time > {time_limit}s"

            if status == "TLE" and attempt < 2: continue
            else: break
        
        max_time = max(max_time, dur); max_mem = max(max_mem, mem)
        if status == "AC" and frac < 1.0: status = "Partial"

        # Calc Points
        pts_str = ""
        if mode == "IOI":
            if batch_name in batch_results: batch_results[batch_name].append(frac)
            if frac == 0.0: failed_batches.add(batch_name)
            pts_str = f"Pts: {frac:g}/1"
            prefix = f"[{batch_name}] {test_name}"
        else:
            p = weight * frac; total_earned_points += p
            pts_str = f"Pts: {p:g}/{weight:g}"
            prefix = f"Test {test_name}"

        if status == "AC": passed += 1
        final_status = _update_final_status(final_status, status)
        _print_test_log(log_callback, prefix, status, frac, dur, mem, mode, pts_str, fb)
        
        fb_db = f"[{pts_str}] {fb}" if pts_str else fb
        details_list.append(_create_detail(test_name, status, dur, fb_db, mem, frac, weight))

        if mode == "ICPC" and frac < 1.0: break

    # 5. Summary
    final_score = 0.0
    if mode == "IOI":
        final_score = _calculate_ioi_score(log_callback, batch_info, batch_results)
    else:
        if total_weight_possible > 0:
            final_score = (total_earned_points / total_weight_possible) * 100
        if mode == "ICPC" and final_status != "Accepted": final_score = 0.0

    final_info = f"Max Time: {max_time:.3f}s | Max Mem: {max_mem:.2f}MB"
    if final_status == "System Error": final_info = "System Error (Check Log)"

    return final_status, final_score, final_info, details_list

# ... (Giữ nguyên các hàm phụ trợ _create_detail, _log_skip, _update_final_status...)
def _create_detail(name, status, time, feedback, memory, frac, weight):
    return {'name': name, 'status': status, 'time': time, 'feedback': feedback, 'memory': memory, 'score_fraction': frac, 'weight': weight}

def _log_skip(log_callback, batch_name, test_name):
    log_callback(f"[{batch_name}] {test_name}: Skipped", "Skipped")

def _update_final_status(current, new_s):
    # Logic update priority: System Error > Stopped > CE > RTE > MLE > TLE > WA > Partial > AC
    prio = lambda s: judge_commons.get_verdict_priority(s)
    if new_s == "Partial": new_s = "Partial Accepted"
    elif new_s == "AC": new_s = "Accepted"
    
    if prio(new_s) > prio(current): return new_s
    return current

def _print_test_log(log, prefix, status, frac, dur, mem, mode, pts_str, fb):
    disp = status
    if status == "Partial": disp = f"Partial ({frac*100:.0f}%)"
    msg = f"{prefix}: {disp} ({dur:.3f}s | {mem:.2f}MB)"
    if mode != "IOI" and pts_str: msg += f" [{pts_str}]"
    if fb: msg += f" [{fb}]"
    
    color = status
    if status == "Partial": color = "Partial"
    elif status == "AC": color = "AC"
    elif status in ["WA", "TLE", "MLE", "RTE"]: color = status
    elif status == "System Error": color = "error"
    else: color = "WA"
    log(msg, color)

def _calculate_ioi_score(log, batch_info, batch_results):
    log("\n=== TỔNG KẾT BATCH (IOI) ===", "info")
    total = 0.0
    for bname, fracs in batch_results.items():
        b_max = batch_info.get(bname, 0)
        min_f = min(fracs) if fracs else 0.0
        b_score = b_max * min_f
        total += b_score
        tag = "AC" if min_f == 1.0 else ("WA" if min_f == 0.0 else "Partial")
        log(f"   + {bname}: {min_f*100:.0f}% -> {b_score:g} / {b_max:g} pts", tag)
    return total