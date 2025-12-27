import os
import json
import shutil
import zipfile
import database

PACKAGE_EXT = ".sjp" # Đuôi file riêng

def export_problem(prob_id, output_path):
    """
    Đóng gói bài tập.
    Lưu ý: output_path phải có đuôi .sjp
    """
    config = database.get_problem_config(prob_id)
    if not config:
        raise Exception("Không tìm thấy thông tin bài tập.")

    prob_dir = os.path.join("problems", prob_id)
    if not os.path.exists(prob_dir):
        raise Exception(f"Thư mục dữ liệu {prob_dir} không tồn tại.")

    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Xử lý Checker
        original_checker = config['checker_path']
        if original_checker and os.path.exists(original_checker) and original_checker != 'None':
            chk_name = os.path.basename(original_checker)
            zf.write(original_checker, arcname=chk_name)
            config['checker_path'] = chk_name 
        else:
            config['checker_path'] = ""

        # Xóa ID trong config để tránh nhầm lẫn khi import vào bài khác
        if 'id' in config: del config['id']

        # Lưu config
        zf.writestr("problem_info.json", json.dumps(config, indent=4))
        
        # Lưu các file phụ
        for f in ["weights.json", "batches.json"]:
            f_path = os.path.join(prob_dir, f)
            if os.path.exists(f_path): zf.write(f_path, arcname=f)
        
        # Lưu Test Cases
        tests_dir = os.path.join(prob_dir, "tests")
        if os.path.exists(tests_dir):
            for root, dirs, files in os.walk(tests_dir):
                for file in files:
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, prob_dir)
                    zf.write(full_path, arcname=rel_path)

    return True

def import_problem(package_path, target_prob_id):
    """
    Import vào một ID cụ thể (Ghi đè).
    """
    if not zipfile.is_zipfile(package_path):
        raise Exception("File package không hợp lệ.")

    # 1. Tạo/Làm sạch thư mục đích
    dest_dir = os.path.join("problems", target_prob_id)
    if os.path.exists(dest_dir):
        # Xóa toàn bộ nội dung cũ để ghi đè sạch sẽ
        shutil.rmtree(dest_dir)
    os.makedirs(dest_dir, exist_ok=True)

    with zipfile.ZipFile(package_path, 'r') as zf:
        if "problem_info.json" not in zf.namelist():
            raise Exception("File gói hỏng (thiếu problem_info.json).")
        
        # 2. Giải nén
        zf.extractall(dest_dir)
        
        # 3. Đọc Config
        with open(os.path.join(dest_dir, "problem_info.json"), "r") as f:
            config = json.load(f)
        
        # 4. Cập nhật ID và Checker Path theo môi trường mới
        config['id'] = target_prob_id
        
        chk_name = config.get('checker_path', '')
        if chk_name:
            # Đường dẫn tuyệt đối mới
            config['checker_path'] = os.path.abspath(os.path.join(dest_dir, chk_name))
        else:
            config['checker_path'] = ""
            
        # 5. Lưu vào DB (Upsert)
        database.upsert_problem(config)
        
    return target_prob_id