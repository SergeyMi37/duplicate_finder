import os
import hashlib
import argparse
from pathlib import Path
from collections import defaultdict
import send2trash
import time

class DuplicateFinder:
    def __init__(self, base_paths, exclude_dirs=None, min_size=1024, progress_callback=None):
        self.base_paths = base_paths
        self.exclude_dirs = exclude_dirs or []
        self.min_size = min_size
        self.file_hashes = defaultdict(list)
        self.duplicates = []
        self.scanned_files = 0
        self.progress_callback = progress_callback
        
    def get_file_hash(self, filepath):
        hash_md5 = hashlib.md5()
        try:
            with open(filepath, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except (IOError, OSError):
            return None
    
    def should_skip(self, filepath):
        path_str = str(filepath)
        
        skip_patterns = ['$Recycle.Bin', 'System Volume Information', 
                        'Recovery', 'Windows', '.tmp']
        
        for pattern in skip_patterns:
            if pattern in path_str:
                return True
        
        for exclude_dir in self.exclude_dirs:
            if exclude_dir in path_str:
                return True
        
        return False
    
    def scan_directory(self, directory):
        try:
            for item in os.listdir(directory):
                full_path = os.path.join(directory, item)
                
                if self.should_skip(full_path):
                    continue
                
                if os.path.isdir(full_path):
                    self.scan_directory(full_path)
                else:
                    self.process_file(full_path)
                    
        except (PermissionError, OSError):
            pass
    
    def count_files(self, directory):
        """Подсчитывает количество файлов в директории"""
        count = 0
        try:
            for item in os.listdir(directory):
                full_path = os.path.join(directory, item)
                
                if self.should_skip(full_path):
                    continue
                
                if os.path.isdir(full_path):
                    count += self.count_files(full_path)
                else:
                    # Проверяем размер файла
                    try:
                        file_size = os.path.getsize(full_path)
                        if file_size >= self.min_size:
                            count += 1
                    except (OSError, IOError):
                        pass
                        
        except (PermissionError, OSError):
            pass
            
        return count
    
    def process_file(self, filepath):
        try:
            # Проверяем размер файла
            file_size = os.path.getsize(filepath)
            if file_size < self.min_size:
                return
            
            self.scanned_files += 1
            if self.scanned_files % 100 == 0:
                print(f"Проверено файлов: {self.scanned_files}")
                if self.progress_callback:
                    self.progress_callback(self.scanned_files)
            
            file_hash = self.get_file_hash(filepath)
            if file_hash is None:
                return
            
            self.file_hashes[file_hash].append(filepath)
            
        except (OSError, IOError):
            pass
    
    def find_duplicates(self):
        print("Начинаем поиск дубликатов...")
        start_time = time.time()
        
        for base_path in self.base_paths:
            if os.path.exists(base_path):
                print(f"Сканируем: {base_path}")
                self.scan_directory(base_path)
            else:
                print(f"Предупреждение: путь {base_path} не существует")
        
        for file_hash, filepaths in self.file_hashes.items():
            if len(filepaths) > 1:
                filepaths.sort(key=lambda x: os.path.getctime(x))
                self.duplicates.append({
                    'hash': file_hash,
                    'files': filepaths,
                    'size': os.path.getsize(filepaths[0])
                })
        
        end_time = time.time()
        print(f"Поиск завершен за {end_time - start_time:.2f} секунд")
        print(f"Найдено {len(self.duplicates)} каталогов дубликатов")
    
    def preview_duplicates(self):
        if not self.duplicates:
            print("Дубликаты не найдены.")
            return
        
        total_size = 0
        print("\n" + "="*60)
        print("НАЙДЕННЫЕ ДУБЛИКАТЫ:")
        print("="*60)
        
        for i, dup_group in enumerate(self.duplicates, 1):
            print(f"\nКаталогов {i} (хеш: {dup_group['hash'][:8]}..., размер: {self.format_size(dup_group['size'])})")
            
            for j, filepath in enumerate(dup_group['files']):
                status = "ОРИГИНАЛ" if j == 0 else "ДУБЛИКАТ"
                ctime = time.ctime(os.path.getctime(filepath))
                print(f"  {status}: {filepath}")
                print(f"        создан: {ctime}")
            
            total_size += dup_group['size'] * (len(dup_group['files']) - 1)
        
        print("\n" + "="*60)
        print(f"Всего можно освободить: {self.format_size(total_size)}")
        print("="*60)
    
    def delete_duplicates(self, dry_run=False):
        if not self.duplicates:
            print("Нет дубликатов для удаления.")
            return
        
        deleted_count = 0
        freed_space = 0
        
        print("\nНачинаем удаление дубликатов...")
        
        for dup_group in self.duplicates:
            original = dup_group['files'][0]
            duplicates = dup_group['files'][1:]

            for duplicate in duplicates:
                try:
                    file_size = os.path.getsize(duplicate)

                    if dry_run:
                        print(f"[DRY RUN] Удален: {duplicate}")
                    else:
                        send2trash.send2trash(duplicate.replace("/","\\"))
                        print(f"Удален: {duplicate}")
                    
                    deleted_count += 1
                    freed_space += file_size
                    
                except Exception as e:
                    print(f"Ошибка при удалении {duplicate}: {e}")
        
        print("\n" + "="*60)
        if dry_run:
            print(f"[DRY RUN] Будет удалено файлов: {deleted_count}")
        else:
            print(f"Удалено файлов: {deleted_count}")
        print(f"Освобождено места: {self.format_size(freed_space)}")
        print("="*60)
    
    def format_size(self, size_bytes):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} TB"

def main():
    parser = argparse.ArgumentParser(description='Поиск и удаление дублированных файлов')
    # parser.add_argument('paths', nargs='*', default=[os.path.expanduser('~')], help='Директории для поиска (по умолчанию: домашняя директория)')
    parser.add_argument('paths', nargs='*', default=[], help='Директории для поиска, через запятую')
    parser.add_argument('--exclude', nargs='+', default=[],
                       help='Директории для исключения, через запятую')
    parser.add_argument('--min-size', type=int, default=1024,
                       help='Минимальный размер файла в байтах (по умолчанию: 1024)')
    parser.add_argument('--preview', action='store_true',
                       help='Только показать дубликаты без удаления')
    parser.add_argument('--dry-run', action='store_true',
                       help='Показать что будет удалено без фактического удаления')
    
    args = parser.parse_args()
    
    finder = DuplicateFinder(
        base_paths=args.paths,
        exclude_dirs=args.exclude,
        min_size=args.min_size
    )
    
    finder.find_duplicates()
    
    if args.preview or args.dry_run:
        finder.preview_duplicates()
    
    if not args.preview:
        if args.dry_run:
            finder.delete_duplicates(dry_run=True)
        else:
            if finder.duplicates:
                confirm = input("\nВы уверены, что хотите удалить дубликаты? (y/N): ")
                if confirm.lower() in ['y', 'yes', 'д', 'да']:
                    finder.delete_duplicates()
                else:
                    print("Удаление отменено.")

if __name__ == "__main__":
    main()