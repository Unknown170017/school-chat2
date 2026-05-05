import os
import zipfile

def create_zip():
    target_zip = os.path.expanduser('~/Desktop/Chatty_Release.zip')
    base_dir = r'C:\Users\ritsu\.gemini\antigravity\scratch\school-chat'
    
    files_to_include = [
        'app.py',
        'database.py',
        'moderation.py',
        'requirements.txt'
    ]
    
    dirs_to_include = ['static', 'templates']
    
    with zipfile.ZipFile(target_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file in files_to_include:
            file_path = os.path.join(base_dir, file)
            if os.path.exists(file_path):
                zf.write(file_path, file)
                
        for d in dirs_to_include:
            dir_path = os.path.join(base_dir, d)
            for root, _, files in os.walk(dir_path):
                for file in files:
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, base_dir)
                    zf.write(full_path, rel_path)

if __name__ == '__main__':
    create_zip()
