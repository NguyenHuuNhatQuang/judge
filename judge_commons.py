import os
import json
import glob

# Cố định thư mục gốc chứa problems
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROBLEMS_DIR = os.path.join(BASE_DIR, "problems")

def get_verdict_priority(verdict):
    prio = {
        "Judging": 0, "Queued": 0, "Skipped": 0,
        "Accepted": 1, "AC": 1, "Partial Accepted": 2, "Partial": 2,
        "WA": 3, "TLE": 4, "MLE": 5, "RTE": 6, "Compilation Error": 7,
        "Stopped": 8, "System Error": 9
    }
    for k, v in prio.items():
        if k == verdict: return v
    return 10

def get_problem_test_dir(prob_id):
    """Lấy đường dẫn tuyệt đối đến thư mục test của bài"""
    return os.path.join(PROBLEMS_DIR, prob_id, "tests")

def load_test_config(prob_id):
    """Load cấu hình cho mode thường (ICPC/OI không có batch)"""
    test_dir = get_problem_test_dir(prob_id)
    # Dùng absolute path cho glob để đảm bảo tìm thấy file
    inputs = sorted(glob.glob(os.path.join(test_dir, "**", "*.inp"), recursive=True))
    
    if not inputs: 
        return [], [], 0.0

    weights_path = os.path.join(PROBLEMS_DIR, prob_id, "weights.json")
    weights_map = {}
    if os.path.exists(weights_path):
        try:
            with open(weights_path, "r") as f: weights_map = json.load(f)
        except: pass
        
    total_weight_possible = 0.0
    test_weights = [] 
    
    for inp in inputs:
        # Tính relpath cẩn thận từ test_dir tuyệt đối
        test_name = os.path.relpath(inp, test_dir).replace(".inp", "")
        # Normalize path separator (đổi \ thành / nếu cần để khớp JSON)
        test_name = test_name.replace("\\", "/")
        
        w = float(weights_map.get(test_name, 1.0))
        test_weights.append((inp, w))
        total_weight_possible += w
        
    return inputs, test_weights, total_weight_possible

def load_ioi_batch_config(prob_id):
    """Load cấu hình cho mode IOI"""
    test_dir = get_problem_test_dir(prob_id)
    inputs = sorted(glob.glob(os.path.join(test_dir, "**", "*.inp"), recursive=True))
    
    config_path = os.path.join(PROBLEMS_DIR, prob_id, "batches.json")
    batch_info = {}
    test_map = {}
    
    if os.path.exists(config_path):
        try:
            with open(config_path, "r") as f:
                data = json.load(f)
                batch_info = data.get("batches", {})
                raw_map = data.get("mapping", {})
                # Chuẩn hóa key trong mapping
                for k, v in raw_map.items():
                    test_map[k.replace("\\", "/")] = v
        except: pass
    
    # Chuẩn hóa lại test name khi trả về để mapping khớp
    # inputs vẫn là đường dẫn tuyệt đối để executor chạy được
    
    return inputs, batch_info, test_map