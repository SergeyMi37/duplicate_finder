import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import time
import os
import logging
from duplicate_finder import DuplicateFinder

# Настройка логирования
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DuplicateFinderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Поиск дубликатов файлов")
        self.root.geometry("900x700")
        
        self.finder = None
        self.duplicates_found = False
        
        # Привязываем событие закрытия по клавише Esc
        self.root.bind('<Escape>', lambda event: self.save_and_exit())
        
        # Привязываем сохранение настроек при закрытии окна
        self.root.protocol("WM_DELETE_WINDOW", self.save_and_exit)
        
        logger.info("Инициализация GUI приложения")
        
        self.setup_ui()
    
    def save_and_exit(self, event=None):
        """Сохраняет настройки и закрывает программу"""
        # TODO self.save_settings()
        logger.info("Пока")
        self.root.destroy()

    def setup_ui(self):
        # Основной фрейм
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Настройка веса для растяжения
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Поля для выбора директорий
        ttk.Label(main_frame, text="Директории для поиска:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        dir_frame = ttk.Frame(main_frame)
        dir_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        dir_frame.columnconfigure(0, weight=1)
        
        self.dir_var = tk.StringVar()
        self.dir_entry = ttk.Entry(dir_frame, textvariable=self.dir_var, state="readonly")
        self.dir_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        ttk.Button(dir_frame, text="Выбрать...", command=self.select_directories).grid(row=0, column=1)
        
        # Минимальный размер файла
        ttk.Label(main_frame, text="Минимальный размер файла (байт):").grid(row=2, column=0, sticky=tk.W, pady=(0, 5))
        
        self.min_size_var = tk.IntVar(value=1024)
        self.min_size_spinbox = ttk.Spinbox(main_frame, from_=0, to=1000000000, textvariable=self.min_size_var)
        self.min_size_spinbox.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Исключаемые директории
        ttk.Label(main_frame, text="Исключаемые директории:").grid(row=4, column=0, sticky=tk.W, pady=(0, 5))
        
        exclude_frame = ttk.Frame(main_frame)
        exclude_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        exclude_frame.columnconfigure(0, weight=1)
        
        self.exclude_var = tk.StringVar()
        self.exclude_entry = ttk.Entry(exclude_frame, textvariable=self.exclude_var)
        self.exclude_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        # добавить в интефейc выбор исключаемых директорий в @/gui_duplicate_finder.py
        #ttk.Button(exclude_frame, text="Добавить...", command=self.select_exclude_directories).grid(row=0, column=1)
        ##ttk.Label(main_frame, text="(перечислите через запятую или используйте кнопку)").grid(row=6, column=0, sticky=tk.W)
        
        # Кнопки управления
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=2, pady=(0, 10))
        
        self.search_button = ttk.Button(button_frame, text="Найти дубликаты", command=self.start_search)
        self.search_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.preview_button = ttk.Button(button_frame, text="Просмотреть", command=self.preview_results, state="disabled")
        self.preview_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.delete_button = ttk.Button(button_frame, text="Удалить дубликаты", command=self.confirm_delete, state="disabled")
        self.delete_button.pack(side=tk.LEFT)
        
        # Прогресс бар
        self.progress = ttk.Progressbar(main_frame, mode='determinate')
        self.progress.grid(row=7, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Статусная метка
        self.status_var = tk.StringVar(value="Готово")
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var)
        self.status_label.grid(row=8, column=0, columnspan=2, sticky=tk.W, pady=(0, 10))
        
        # Область вывода результатов
        ttk.Label(main_frame, text="Результаты:").grid(row=9, column=0, sticky=tk.W, pady=(0, 5))
        
        self.result_text = scrolledtext.ScrolledText(main_frame, height=20, width=80)
        self.result_text.grid(row=10, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Настройка веса для растяжения текстовой области
        main_frame.rowconfigure(10, weight=1)
    
    def select_directories(self):
        # Открываем диалог выбора директории несколько раз для выбора нескольких директорий
        dirs = []
        while True:
            selected_dir = filedialog.askdirectory()
            if selected_dir:
                dirs.append(selected_dir)
                
                # Спрашиваем пользователя, хочет ли он выбрать еще директорию
                result = messagebox.askyesno("Выбор директорий", "Выбрать еще одну директорию?")
                if not result:
                    break
            else:
                # Если пользователь нажал отмену, выходим из цикла
                break
        
        if dirs:
            self.selected_dirs = dirs
            self.dir_var.set(", ".join(self.selected_dirs))
    
    def start_search(self):
        logger.info("Начало поиска дубликатов")
        if not hasattr(self, 'selected_dirs') or not self.selected_dirs:
            messagebox.showwarning("Предупреждение", "Пожалуйста, выберите хотя бы одну директорию для поиска.")
            return
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, "... ищем\n")
        self.delete_button.config(state="disabled")
        
        # Получаем параметры
        exclude_dirs = [d.strip() for d in self.exclude_var.get().split(',') if d.strip()]
        min_size = self.min_size_var.get()
        
        # Создаем экземпляр DuplicateFinder
        logger.info(f"Создание экземпляра DuplicateFinder с параметрами: paths={self.selected_dirs}, exclude={exclude_dirs}, min_size={min_size}")
        self.finder = DuplicateFinder(
            base_paths=self.selected_dirs,
            exclude_dirs=exclude_dirs,
            min_size=min_size,
            progress_callback=self.update_progress
        )
        
        # Сбросим счетчик файлов
        self.total_scanned = 0
        self.progress['value'] = 0
        
        # Подсчитываем общее количество файлов
        self.total_files = 0
        for base_path in self.selected_dirs:
            count = self.finder.count_files(base_path)
            self.total_files += count
            logger.debug(f"Файлов в директории {base_path}: {count}")
        
        logger.info(f"Всего файлов для сканирования: {self.total_files}")
        
        # Запускаем поиск в отдельном потоке
        self.search_thread = threading.Thread(target=self.run_search)
        self.search_thread.daemon = True
        self.search_thread.start()
    
    def run_search(self):
        try:
            # Блокируем кнопки во время поиска
            self.root.after(0, lambda: (
                self.search_button.config(state="disabled"),
                self.preview_button.config(state="disabled"),
                self.delete_button.config(state="disabled"),  # Деактивируем кнопку удаления при новом поиске
                self.status_var.set("Поиск дубликатов...")
            ))
            
            # Выполняем поиск
            logger.info("Начало выполнения поиска дубликатов")
            self.finder.find_duplicates()
            logger.info("Поиск дубликатов завершен")
            
            # Обновляем интерфейс после завершения поиска
            logger.info("Вызов on_search_complete из run_search")
            self.root.after(0, self.on_search_complete)

            ###
            logger.info(f"Поиск завершен. Найдено {len(self.finder.duplicates)} каталогов дубликатов")
            self.search_button.config(state="enabled")
            self.preview_button.config(state="normal")
            self.duplicates_found = True
            
            if self.finder.duplicates:
                self.status_var.set(f"Поиск завершен. Найдено {len(self.finder.duplicates)} каталогов дубликатов.")
                self.delete_button.config(state="normal")  # Активируем кнопку удаления, если дубликаты найдены
                logger.info("Кнопка 'Удалить' активирована")
            else:
                self.status_var.set("Поиск завершен. Дубликаты не найдены.")
                self.delete_button.config(state="disabled")  # Деактивируем кнопку удаления, если дубликаты не найдены
                logger.info("Кнопка 'Удалить' деактивирована, так как дубликаты не найдены")
            ###
        except Exception as e:
            logger.error(f"Ошибка в run_search: {str(e)}")
            self.root.after(0, lambda: (
                self.search_button.config(state="enabled"),
                self.preview_button.config(state="disabled"),
                self.delete_button.config(state="disabled"),
                self.status_var.set(f"Ошибка: {str(e)}")
            ))
    
    def update_progress(self, scanned_files):
        # Обновляем количество просканированных файлов
        self.total_scanned = scanned_files
        
        # Обновляем прогресс бар, если возможно
        if hasattr(self, 'total_files') and self.total_files > 0:
            progress_percent = (scanned_files / self.total_files) * 100
            self.root.after(0, lambda: setattr(self.progress, 'value', progress_percent))
            self.root.after(0, lambda: self.status_var.set(f"Проверено файлов: {scanned_files}/{self.total_files} ({progress_percent:.1f}%)"))
        else:
            self.root.after(0, lambda: self.status_var.set(f"Проверено файлов: {scanned_files}"))
    
    def on_search_complete(self):
        logger.info(f"Поиск завершен. Найдено {len(self.finder.duplicates)} каталогов дубликатов")
        print(f"DEBUG: Поиск завершен. Найдено {len(self.finder.duplicates)} каталогов дубликатов")
        self.search_button.config(state="enabled")
        self.preview_button.config(state="normal")
        self.duplicates_found = True
        
        print(f"DEBUG: Длина списка дубликатов: {len(self.finder.duplicates)}")
        print(f"DEBUG: Состояние кнопки удаления до изменений: {self.delete_button['state']}")
        
        if self.finder.duplicates:
            self.status_var.set(f"Поиск завершен. Найдено {len(self.finder.duplicates)} каталогов дубликатов.")
            self.delete_button.config(state="normal")  # Активируем кнопку удаления, если дубликаты найдены
            logger.info("Кнопка 'Удалить' активирована")
            print("DEBUG: Кнопка 'Удалить' активирована")
        else:
            self.status_var.set("Поиск завершен. Дубликаты не найдены.")
            self.delete_button.config(state="disabled")  # Деактивируем кнопку удаления, если дубликаты не найдены
            logger.info("Кнопка 'Удалить' деактивирована, так как дубликаты не найдены")
            print("DEBUG: Кнопка 'Удалить' деактивирована, так как дубликаты не найдены")
        
        print(f"DEBUG: Состояние кнопки удаления после изменений: {self.delete_button['state']}")
        
        # Принудительно обновляем интерфейс
        self.root.update_idletasks()
    
    def run_search_error(self, error):
        self.root.after(0, lambda: (
            self.search_button.config(state="enabled"),
            self.status_var.set(f"Ошибка: {str(error)}")
        ))
    
    def on_search_complete(self):
        self.search_button.config(state="enabled")
        self.preview_button.config(state="normal")
        self.duplicates_found = True
        
        if self.finder.duplicates:
            self.status_var.set(f"Поиск завершен. Найдено {len(self.finder.duplicates)} каталогов дубликатов.")
        else:
            self.status_var.set("Поиск завершен. Дубликаты не найдены.")
    
    def preview_results(self):
        if not self.finder or not self.duplicates_found:
            messagebox.showinfo("Информация", "Сначала выполните поиск дубликатов.")
            return
        
        # Очищаем область вывода
        self.result_text.delete(1.0, tk.END)
        
        if not self.finder.duplicates:
            self.result_text.insert(tk.END, "Дубликаты не найдены.\n")
            return
        
        total_size = 0
        self.result_text.insert(tk.END, "="*60 + "\n")
        self.result_text.insert(tk.END, "НАЙДЕННЫЕ ДУБЛИКАТЫ:\n")
        self.result_text.insert(tk.END, "="*60 + "\n")
        
        for i, dup_group in enumerate(self.finder.duplicates, 1):
            size_formatted = self.finder.format_size(dup_group['size'])
            self.result_text.insert(tk.END, f"\nКаталог {i} (хеш: {dup_group['hash'][:8]}..., размер: {size_formatted})\n")
            
            for j, filepath in enumerate(dup_group['files']):
                status = "ОРИГИНАЛ" if j == 0 else "ДУБЛИКАТ"
                ctime = time.ctime(os.path.getctime(filepath))
                self.result_text.insert(tk.END, f"  {status}: {filepath}\n")
                self.result_text.insert(tk.END, f"        создан: {ctime}\n")
            
            total_size += dup_group['size'] * (len(dup_group['files']) - 1)
        
        self.result_text.insert(tk.END, "\n" + "="*60 + "\n")
        self.result_text.insert(tk.END, f"Всего можно освободить: {self.finder.format_size(total_size)}\n")
        self.result_text.insert(tk.END, "="*60 + "\n")
    
    def confirm_delete(self):
        if not self.finder or not self.duplicates_found:
            messagebox.showinfo("Информация", "Сначала выполните поиск дубликатов.")
            return
        
        if not self.finder.duplicates:
            messagebox.showinfo("Информация", "Нет дубликатов для удаления.")
            return
        
        result = messagebox.askyesno(
            "Подтверждение",
            f"Вы действительно хотите удалить {sum(len(group['files']) - 1 for group in self.finder.duplicates)} дубликатов?\n\n"
            f"Это действие переместит файлы в корзину."
        )
        
        if result:
            self.delete_thread = threading.Thread(target=self.perform_deletion)
            self.delete_thread.daemon = True
            self.delete_thread.start()
    
    def perform_deletion(self):
        try:
            self.root.after(0, lambda: (
                self.search_button.config(state="disabled"),
                self.preview_button.config(state="disabled"),
                self.delete_button.config(state="disabled"),
                self.status_var.set("Удаление дубликатов...")
            ))
            
            # Выполняем удаление
            self.finder.delete_duplicates()
            
            # Обновляем интерфейс после завершения
            self.root.after(0, self.on_deletion_complete)
        except Exception as e:
            self.root.after(0, lambda: (
                self.search_button.config(state="enabled"),
                self.preview_button.config(state="normal"),
                self.delete_button.config(state="normal"),
                self.status_var.set(f"Ошибка при удалении: {str(e)}")
            ))
    
    def on_deletion_complete(self):
        self.search_button.config(state="enabled")
        self.preview_button.config(state="normal")
        self.delete_button.config(state="normal")
        self.status_var.set("Удаление завершено.")


def main():
    root = tk.Tk()
    app = DuplicateFinderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()