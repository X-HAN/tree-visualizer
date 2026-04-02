import json
import os
import tkinter as tk
from tkinter import ttk
import traceback
from datetime import datetime


# ==================== DEBUG LOGGER ====================
class DebugLogger:
    """Система логування для діагностики"""
    
    def __init__(self, log_file='tree_debug.log'):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.log_path = os.path.join(script_dir, log_file)
        self.log("="*60)
        self.log("НОВИЙ ЗАПУСК ПРОГРАМИ")
        self.log(f"Час: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.log("="*60)
    
    def log(self, message):
        """Записати повідомлення в лог"""
        timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
        with open(self.log_path, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {message}\n")
    
    def log_event(self, event_name, **kwargs):
        """Логувати подію з параметрами"""
        self.log(f"\n{'='*50}")
        self.log(f"ПОДІЯ: {event_name}")
        for key, value in kwargs.items():
            self.log(f"  {key}: {value}")
    
    def log_stack(self):
        """Логувати call stack"""
        stack = traceback.format_stack()
        self.log("CALL STACK:")
        for line in stack[-5:-1]:  # Останні 5 викликів
            self.log(f"  {line.strip()}")
    
    def log_state(self, obj_name, obj_value):
        """Логувати стан змінної/об'єкта"""
        self.log(f"СТАН [{obj_name}]: {obj_value}")

# Глобальний logger
logger = DebugLogger()


# ==================== DATA MODEL ====================
class Node:
    """Модель даних для вузла дерева (незалежна від відображення)"""
    
    def __init__(self, name, width=150, height=60):
        self.name = name
        self.width = width    # Розмір ноди (для розрахунків)
        self.height = height
        self.children = []
        self.expanded = False
        
        # Позиції (обчислюються layout калькулятором)
        self.x_pos = 0
        self.y_pos = 0
        
        # Розміри піддерева (обчислюються layout калькулятором)
        self.total_width = width   # Для горизонтального layout
        self.total_height = height # Для вертикального layout

    def toggle_expand(self):
        """Розгорнути/згорнути вузол"""
        self.expanded = not self.expanded

    def get_depth(self):
        """Отримати глибину вкладеності"""
        if not self.children:
            return 0
        return 1 + max(child.get_depth() for child in self.children)

    def count_nodes(self):
        """Порахувати кількість вузлів у піддереві"""
        count = 1
        for child in self.children:
            count += child.count_nodes()
        return count

    def count_direct_children(self):
        """Порахувати кількість прямих дітей"""
        return len(self.children)
    
    def count_all_descendants(self):
        """Порахувати кількість всіх нащадків (без себе)"""
        if not self.children:
            return 0
        count = len(self.children)
        for child in self.children:
            count += child.count_all_descendants()
        return count


# ==================== DATA LOADER ====================
class DataLoader:
    """Завантаження даних дерева з різних джерел"""
    
    @staticmethod
    def load_from_json(filename):
        """Завантажити дерево з JSON файлу"""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        filepath = os.path.join(script_dir, filename)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return DataLoader._build_tree_from_dict(data)
    
    @staticmethod
    def _build_tree_from_dict(data):
        """Рекурсивно створити дерево з словника"""
        node = Node(data['name'])
        for child_data in data.get('children', []):
            child_node = DataLoader._build_tree_from_dict(child_data)
            node.children.append(child_node)
        return node


# ==================== LAYOUT CALCULATORS ====================
class LayoutCalculator:
    """Базовий клас для розрахунку позицій нод"""
    
    def __init__(self, spacing=20):
        self.spacing = spacing
    
    def calculate_layout(self, root, start_x, start_y):
        """Розрахувати позиції всіх нод (перевизначається в нащадках)"""
        raise NotImplementedError


class VerticalLayout(LayoutCalculator):
    """Вертикальний layout: Root зверху, діти внизу, growth вниз"""
    
    def __init__(self, level_spacing=200, node_spacing=20):
        super().__init__(node_spacing)
        self.level_spacing = level_spacing  # Вертикальна відстань між рівнями
        self.node_spacing = node_spacing    # Горизонтальна відстань між нодами
    
    def calculate_layout(self, root, start_x=100, start_y=50):
        """Розрахувати вертикальний layout"""
        self._calculate_widths(root)
        self._set_positions(root, start_x, start_y, level=0)
        return root
    
    def _calculate_widths(self, node):
        """Розрахувати ширину піддерева (знизу вгору)"""
        if not node.expanded or not node.children:
            node.total_width = node.width
            return node.total_width
        
        children_width = sum(self._calculate_widths(child) for child in node.children)
        children_width += self.node_spacing * (len(node.children) - 1)
        
        node.total_width = max(node.width, children_width)
        return node.total_width
    
    def _set_positions(self, node, start_x, start_y, level):
        """Розставити позиції (зверху вниз)"""
        if node.expanded and node.children:
            # Розставляємо дітей
            current_child_x = start_x
            child_y = start_y + self.level_spacing
            
            for child in node.children:
                self._set_positions(child, current_child_x, child_y, level + 1)
                current_child_x += child.total_width + self.node_spacing
            
            # Центруємо батька відносно дітей
            first_child_x = node.children[0].x_pos
            last_child_x = node.children[-1].x_pos
            node.x_pos = (first_child_x + last_child_x) / 2
            node.y_pos = start_y
        else:
            node.x_pos = start_x
            node.y_pos = start_y


class HorizontalLayout(LayoutCalculator):
    """Горизонтальний layout: Root зліва, діти справа, growth вправо"""
    
    def __init__(self, level_spacing=200, node_spacing=20):
        super().__init__(node_spacing)
        self.level_spacing = level_spacing  # Горизонтальна відстань між рівнями
        self.node_spacing = node_spacing    # Вертикальна відстань між нодами
    
    def calculate_layout(self, root, start_x=100, start_y=50):
        """Розрахувати горизонтальний layout"""
        self._calculate_heights(root)
        self._set_positions(root, start_x, start_y, level=0)
        return root
    
    def _calculate_heights(self, node):
        """Розрахувати висоту піддерева (знизу вгору)"""
        if not node.expanded or not node.children:
            node.total_height = node.height
            return node.total_height
        
        children_height = sum(self._calculate_heights(child) for child in node.children)
        children_height += self.node_spacing * (len(node.children) - 1)
        
        node.total_height = max(node.height, children_height)
        return node.total_height
    
    def _set_positions(self, node, start_x, start_y, level):
        """Розставити позиції (зліва направо)"""
        if node.expanded and node.children:
            # Розставляємо дітей
            current_child_y = start_y
            child_x = start_x + self.level_spacing
            
            for child in node.children:
                self._set_positions(child, child_x, current_child_y, level + 1)
                current_child_y += child.total_height + self.node_spacing
            
            # Центруємо батька відносно дітей
            first_child_y = node.children[0].y_pos
            last_child_y = node.children[-1].y_pos
            node.y_pos = (first_child_y + last_child_y) / 2
            node.x_pos = start_x
        else:
            node.x_pos = start_x
            node.y_pos = start_y


# ==================== RENDERER ====================
class TreeRenderer:
    """Рендеринг дерева на Canvas (незалежний від layout)"""
    
    def __init__(self, canvas, colors=None):
        self.canvas = canvas
        # Дизайн з Edit Jump Zone.py
        self.colors = colors or {
            'bg': '#2d2d2d',
            'node_bg': '#3a3a3a',
            'node_border': '#5c8cc4',
            'node_text': '#ffffff',
            'button_bg': '#4a4a4a',
            'button_text': '#d0d0d0',
            'button_hover': '#6c9cd4',
            'button_border': '#5c8cc4',
            'line': '#4a4a4a',
            'accent': '#5c8cc4'
        }
        self.canvas_items = {}
        self.node_objects = {}  # {node: canvas_items}
        self.node_id_map = {}   # {canvas_item_id: node} для швидкого пошуку
        self.scale = 1.0  # Поточний масштаб
    
    def clear(self):
        """Очистити canvas"""
        self.canvas.delete("all")
        self.canvas_items.clear()
        self.node_objects.clear()
    
    def render_tree(self, root, is_vertical, on_toggle_callback, selected_nodes, scale=1.0):
        """Відобразити дерево з урахуванням масштабу"""
        logger.log_event("RENDER_TREE", 
                        selected_count=len(selected_nodes),
                        scale=scale,
                        is_vertical=is_vertical)
        self.clear()
        self.scale = scale
        self.selected_nodes = selected_nodes  # Зберігаємо список виділених нод
        self.node_id_map = {}  # Мапінг canvas_id -> node для швидкого пошуку
        self._draw_node(root, is_vertical, on_toggle_callback, level=0)
        logger.log_state("node_id_map_size", len(self.node_id_map))
        logger.log_state("node_id_map_keys", list(self.node_id_map.keys())[:10])  # Перші 10
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def _draw_node(self, node, is_vertical, on_toggle_callback, level):
        """Намалювати одну ноду та її дітей"""
        # Застосовуємо масштаб
        s = self.scale
        x, y = node.x_pos * s, node.y_pos * s
        w, h = node.width * s, node.height * s
        
        # Малюємо лінії до дітей (ПЕРЕД нодами, щоб були ззаду)
        if node.expanded and node.children:
            if is_vertical:
                # Вертикальний: лінії йдуть вниз
                for child in node.children:
                    self.canvas.create_line(
                        x + w / 2, y + h,
                        child.x_pos * s + child.width * s / 2, child.y_pos * s,
                        fill=self.colors['line'], width=max(1, int(2 * s)), smooth=True
                    )
            else:
                # Горизонтальний: лінії йдуть вправо
                for child in node.children:
                    self.canvas.create_line(
                        x + w, y + h / 2,
                        child.x_pos * s, child.y_pos * s + child.height * s / 2,
                        fill=self.colors['line'], width=max(1, int(2 * s)), smooth=True
                    )
        
        # Прямокутник ноди (стиль Edit Jump Zone)
        # Перевіряємо чи нода виділена
        is_selected = node in self.selected_nodes
        border_color = '#FFD700' if is_selected else self.colors['node_border']  # Золотий колір для виділених
        border_width = max(1, int(3 * s)) if is_selected else max(1, int(2 * s))
        
        rect_id = self.canvas.create_rectangle(
            x, y, x + w, y + h,
            fill=self.colors['node_bg'],
            outline=border_color,
            width=border_width,
            tags=f"node_{id(node)}"
        )
        
        # Текст ноди (вище, щоб залишити місце для кнопки)
        font_size = max(8, int(10 * s))
        text_id = self.canvas.create_text(
            x + w / 2, y + h / 2 - 8 * s,
            text=node.name,
            fill=self.colors['node_text'],
            font=("Segoe UI", font_size, "bold"),
            width=w - 10 * s,
            tags=f"node_{id(node)}"
        )
        
        # Зберігаємо посилання
        self.node_objects[node] = {'rect': rect_id, 'text': text_id}
        
        # Зберігаємо в мапінг для виділення
        self.node_id_map[rect_id] = node
        self.node_id_map[text_id] = node
        logger.log(f"  Нода '{node.name}': rect_id={rect_id}, text_id={text_id}, is_selected={is_selected}")
        
        # Кнопка (якщо є діти) - стиль Edit Jump Zone
        if node.children:
            direct = node.count_direct_children()
            total = node.count_all_descendants()
            button_text = f"({direct}) ({total})"
            
            # Позиція кнопки (знизу по центру, на нижньому борді)
            btn_x = x + w / 2
            btn_y = y + h - 12 * s
            btn_w = 75 * s
            btn_h = 18 * s
            
            # Фон кнопки з rounded corners ефектом
            button_bg_id = self.canvas.create_rectangle(
                btn_x - btn_w / 2, btn_y - btn_h / 2,
                btn_x + btn_w / 2, btn_y + btn_h / 2,
                fill=self.colors['button_bg'],
                outline=self.colors['button_border'] if node.expanded else self.colors['button_bg'],
                width=max(1, int(1 * s)),
                tags=f"button_{id(node)}"
            )
            
            # Текст кнопки
            btn_font_size = max(6, int(8 * s))
            button_text_id = self.canvas.create_text(
                btn_x, btn_y,
                text=button_text,
                fill=self.colors['button_text'],
                font=("Segoe UI", btn_font_size, "bold"),
                tags=f"button_{id(node)}"
            )
            
            # Зберігаємо
            self.node_objects[node]['button_bg'] = button_bg_id
            self.node_objects[node]['button_text'] = button_text_id
            
            # Обробники подій
            self.canvas.tag_bind(f"button_{id(node)}", "<Button-1>",
                               lambda e, n=node: on_toggle_callback(n))
            self.canvas.tag_bind(f"button_{id(node)}", "<Enter>",
                               lambda e, bid=button_bg_id: self._on_button_hover(bid, True))
            self.canvas.tag_bind(f"button_{id(node)}", "<Leave>",
                               lambda e, bid=button_bg_id: self._on_button_hover(bid, False))
        
        # Рекурсивно малюємо дітей
        if node.expanded and node.children:
            for child in node.children:
                self._draw_node(child, is_vertical, on_toggle_callback, level + 1)
    
    def _on_button_hover(self, button_id, is_hover):
        """Ефект при наведенні (стиль Edit Jump Zone)"""
        if is_hover:
            self.canvas.itemconfig(button_id, 
                                  outline=self.colors['button_hover'],
                                  fill=self.colors['button_hover'])
        else:
            self.canvas.itemconfig(button_id, 
                                  outline=self.colors['button_bg'],
                                  fill=self.colors['button_bg'])



# ==================== HELPER FUNCTIONS ====================
def expand_all(node):
    """Розгорнути всі вузли в дереві"""
    node.expanded = True
    for child in node.children:
        expand_all(child)


def collapse_all(node):
    """Згорнути всі вузли в дереві"""
    node.expanded = False
    for child in node.children:
        collapse_all(child)


# ==================== MAIN UI CLASS ====================
class TreeVisualizer:
    """Головний UI клас для візуалізації дерева"""
    
    def __init__(self, root_node, config=None):
        self.root_node = root_node
        self.is_vertical = True  # Поточний режим (True = вертикальний, False = горизонтальний)
        
        # Конфігурація (з дефолтними значеннями)
        self.config = config or {}
        self.CANVAS_MARGIN = self.config.get('canvas_margin', 80)
        self.zoom_min = self.config.get('zoom_min', 0.1)
        self.zoom_max = self.config.get('zoom_max', 5.0)
        self.zoom_in_factor = self.config.get('zoom_in_factor', 1.1)
        self.zoom_out_factor = self.config.get('zoom_out_factor', 0.9)
        self.fit_padding = self.config.get('fit_padding', 0.85)
        
        # Створення компонентів
        self.window = tk.Tk()
        self.window.title(self.config.get('window_title', 'Tree Visualizer'))
        self.window.geometry(self.config.get('window_size', '1200x800'))
        self.window.configure(bg=self.config.get('window_bg', '#2d2d2d'))
        
        # Layout калькулятори (з конфігурацією)
        layout_config = self.config.get('layout', {})
        self.vertical_layout = VerticalLayout(
            level_spacing=layout_config.get('level_spacing', 200),
            node_spacing=layout_config.get('node_spacing', 20)
        )
        self.horizontal_layout = HorizontalLayout(
            level_spacing=layout_config.get('level_spacing', 200),
            node_spacing=layout_config.get('node_spacing', 20)
        )
        
        # Renderer (з колірною схемою)
        self.renderer = None  # Створимо після створення canvas
        
        # Camera control variables
        self.drag_node = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.offset_x = 0  # Зміщення камери
        self.offset_y = 0
        self.scale = 1.0   # Масштаб камери
        self.is_panning = False  # Переміщення камери коліщком
        
        # Виділення нод
        self.selected_nodes = []  # Список виділених нод
        
        # Прямокутне виділення (rubber band)
        self.selection_rect = None  # ID прямокутника виділення на canvas
        self.selection_start_x = 0
        self.selection_start_y = 0
        self.is_selecting = False  # Чи проводимо прямокутне виділення
        
        # Створюємо UI
        self.create_ui()
        
        # Ініціалізуємо renderer (з колірною схемою)
        colors = self.config.get('colors', None)
        self.renderer = TreeRenderer(self.canvas, colors=colors)
        
        # Прив'язка drag & drop
        self.setup_drag_and_drop()
        
        # Прив'язка клавіатури (використовуємо загальний обробник для незалежності від розкладки)
        self.window.bind("<KeyPress>", self.on_key_press)
        
        # Початкове відображення
        self.redraw_tree()
    
    def create_ui(self):
        """Створює елементи інтерфейсу"""
        # ===== ВЕРХНЯ ПАНЕЛЬ =====
        top_frame = tk.Frame(self.window, bg="#3a3a3a", height=60)
        top_frame.pack(side=tk.TOP, fill=tk.X)
        top_frame.pack_propagate(False)
        
        # Заголовок
        title_label = tk.Label(top_frame, text="Tree Visualizer", 
                              font=("Segoe UI", 12, "bold"),
                              bg="#3a3a3a", fg="#d0d0d0")
        title_label.pack(side=tk.LEFT, padx=15, pady=10)
        
        # Індикатор режиму
        self.mode_label = tk.Label(top_frame, text="[VERTICAL]", 
                                  font=("Segoe UI", 9),
                                  bg="#3a3a3a", fg="#5c8cc4")
        self.mode_label.pack(side=tk.LEFT, padx=5)
        
        # Індикатор масштабу
        self.zoom_label = tk.Label(top_frame, text="Zoom: 100%", 
                                  font=("Segoe UI", 9),
                                  bg="#3a3a3a", fg="#a0a0a0")
        self.zoom_label.pack(side=tk.LEFT, padx=10)
        
        # Кнопки управління (справа)
        btn_frame = tk.Frame(top_frame, bg="#3a3a3a")
        btn_frame.pack(side=tk.RIGHT, padx=15)
        
        # Кнопка перемикання режиму
        self.toggle_mode_btn = tk.Button(btn_frame, text="↔ Switch to Horizontal", 
                                        command=self.toggle_mode,
                                        bg="#5c8cc4", fg="#ffffff", relief=tk.FLAT,
                                        font=("Segoe UI", 9, "bold"), padx=20, pady=7,
                                        cursor="hand2")
        self.toggle_mode_btn.pack(side=tk.LEFT, padx=5)
        
        # Expand All
        expand_btn = tk.Button(btn_frame, text="Expand All", 
                              command=self.expand_all_nodes,
                              bg="#4a4a4a", fg="#d0d0d0", relief=tk.FLAT,
                              font=("Segoe UI", 9), padx=15, pady=7,
                              cursor="hand2")
        expand_btn.pack(side=tk.LEFT, padx=5)
        expand_btn.bind("<Enter>", lambda e: expand_btn.config(bg="#5a5a5a"))
        expand_btn.bind("<Leave>", lambda e: expand_btn.config(bg="#4a4a4a"))
        
        # Collapse All
        collapse_btn = tk.Button(btn_frame, text="Collapse All",
                                command=self.collapse_all_nodes,
                                bg="#4a4a4a", fg="#d0d0d0", relief=tk.FLAT,
                                font=("Segoe UI", 9), padx=15, pady=7,
                                cursor="hand2")
        collapse_btn.pack(side=tk.LEFT, padx=5)
        collapse_btn.bind("<Enter>", lambda e: collapse_btn.config(bg="#5a5a5a"))
        collapse_btn.bind("<Leave>", lambda e: collapse_btn.config(bg="#4a4a4a"))
        
        # Reset Camera
        reset_btn = tk.Button(btn_frame, text="⟲ Reset View",
                             command=self.reset_camera,
                             bg="#4a4a4a", fg="#d0d0d0", relief=tk.FLAT,
                             font=("Segoe UI", 9), padx=12, pady=7,
                             cursor="hand2")
        reset_btn.pack(side=tk.LEFT, padx=5)
        reset_btn.bind("<Enter>", lambda e: reset_btn.config(bg="#5a5a5a"))
        reset_btn.bind("<Leave>", lambda e: reset_btn.config(bg="#4a4a4a"))
        
        # Fit All (центрування по всіх нодах)
        fit_btn = tk.Button(btn_frame, text="⊡ Fit All (F)",
                           command=self.fit_all,
                           bg="#4a4a4a", fg="#d0d0d0", relief=tk.FLAT,
                           font=("Segoe UI", 9), padx=12, pady=7,
                           cursor="hand2")
        fit_btn.pack(side=tk.LEFT, padx=5)
        fit_btn.bind("<Enter>", lambda e: fit_btn.config(bg="#5a5a5a"))
        fit_btn.bind("<Leave>", lambda e: fit_btn.config(bg="#4a4a4a"))
        
        # ===== CANVAS З SCROLLBARS =====
        canvas_frame = tk.Frame(self.window, bg="#2d2d2d")
        canvas_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg="#2d2d2d", highlightthickness=0)
        
        v_scrollbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL,
                                  command=self.canvas.yview, bg="#3a3a3a")
        h_scrollbar = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL,
                                  command=self.canvas.xview, bg="#3a3a3a")
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set,
                             xscrollcommand=h_scrollbar.set)
        
        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
    
    def toggle_mode(self):
        """Перемикає між вертикальним та горизонтальним режимом"""
        self.is_vertical = not self.is_vertical
        
        # Скидаємо offset при зміні режиму
        self.offset_x = 0
        self.offset_y = 0
        
        # Оновлюємо UI
        if self.is_vertical:
            self.mode_label.config(text="[VERTICAL]")
            self.toggle_mode_btn.config(text="↔ Switch to Horizontal")
        else:
            self.mode_label.config(text="[HORIZONTAL]")
            self.toggle_mode_btn.config(text="↕ Switch to Vertical")
        
        # Перемальовуємо
        self.redraw_tree()
    
    def redraw_tree(self):
        """Перемальовує дерево з використанням поточного layout"""
        # Оновлюємо canvas щоб отримати правильні розміри
        self.canvas.update_idletasks()
        
        # Вибираємо layout калькулятор
        layout = self.vertical_layout if self.is_vertical else self.horizontal_layout
        
        # Розраховуємо початкову позицію з центруванням
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # Якщо canvas ще не відображено, використовуємо дефолтні значення
        if canvas_width < 10:
            canvas_width = 1200
        if canvas_height < 10:
            canvas_height = 800
        
        if self.is_vertical:
            # Вертикальний режим: зліва з margin, по центру по Y
            start_x = self.CANVAS_MARGIN + self.offset_x
            start_y = canvas_height / 2 + self.offset_y
        else:
            # Горизонтальний режим: зверху з margin, по центру по X
            start_x = canvas_width / 2 + self.offset_x
            start_y = self.CANVAS_MARGIN + self.offset_y
        
        # Розраховуємо позиції
        layout.calculate_layout(self.root_node, start_x=start_x, start_y=start_y)
        
        # Рендеримо з урахуванням масштабу
        self.renderer.render_tree(self.root_node, self.is_vertical, self.on_node_toggle, self.selected_nodes, self.scale)
    
    def setup_drag_and_drop(self):
        """Налаштування контролів камери"""
        # Ліва кнопка - виділення ноди або початок прямокутного виділення
        self.canvas.bind("<Button-1>", self.on_left_click)
        self.canvas.bind("<B1-Motion>", self.on_left_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_release)
        
        # Права кнопка - зняття виділення / переміщення root ноди
        self.canvas.bind("<Button-3>", self.on_right_click)
        self.canvas.bind("<B3-Motion>", self.on_drag_motion)
        self.canvas.bind("<ButtonRelease-3>", self.on_drag_end)
        
        # Коліщко миші - переміщення камери (pan)
        self.canvas.bind("<Button-2>", self.on_pan_start)  # Затискання коліщка
        self.canvas.bind("<B2-Motion>", self.on_pan_motion)
        self.canvas.bind("<ButtonRelease-2>", self.on_pan_end)
        
        # Прокручування коліщка - масштабування (zoom)
        self.canvas.bind("<MouseWheel>", self.on_zoom)  # Windows/Linux
        self.canvas.bind("<Button-4>", self.on_zoom)    # Linux scroll up
        self.canvas.bind("<Button-5>", self.on_zoom)    # Linux scroll down
    
    def on_left_click(self, event):
        """Початок дії лівої кнопки: виділення ноди або початок прямокутного виділення"""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        logger.log_event("LEFT_BUTTON_DOWN", x=x, y=y, event_x=event.x, event_y=event.y)
        
        # Шукаємо всі елементи під курсором
        items = self.canvas.find_overlapping(x, y, x, y)
        logger.log_state("items_found", items)
        logger.log_state("items_count", len(items))
        
        clicked_node = None
        is_button_click = False
        
        # Перевіряємо чи це клік на кнопці спершу
        for item in items:
            tags = self.canvas.gettags(item)
            logger.log(f"  Item {item}: tags={tags}")
            for tag in tags:
                if tag.startswith("button_"):
                    is_button_click = True
                    logger.log(f"  >>> КЛІК НА КНОПЦІ! tag={tag}")
                    break
            if is_button_click:
                return  # Обробляється в on_node_toggle, не виділяємо
        
        # Тепер шукаємо ноду через мапінг
        logger.log_state("node_id_map_exists", hasattr(self.renderer, 'node_id_map'))
        if hasattr(self.renderer, 'node_id_map'):
            logger.log_state("node_id_map_size", len(self.renderer.node_id_map))
        
        for item in items:
            logger.log(f"  Перевірка item {item} в node_id_map...")
            if hasattr(self.renderer, 'node_id_map') and item in self.renderer.node_id_map:
                clicked_node = self.renderer.node_id_map[item]
                logger.log(f"  >>> ЗНАЙДЕНО НОДУ: '{clicked_node.name}'")
                break
            else:
                logger.log(f"  Item {item} НЕ знайдено в node_id_map")
        
        logger.log_state("clicked_node", clicked_node.name if clicked_node else None)
        logger.log_state("selected_nodes_before", [n.name for n in self.selected_nodes])
        
        if clicked_node:
            # Кликнули на ноду - перемикаємо виділення
            if clicked_node in self.selected_nodes:
                self.selected_nodes.remove(clicked_node)
                logger.log(f"  >>> ЗНЯЛИ ВИДІЛЕННЯ з '{clicked_node.name}'")
            else:
                self.selected_nodes.append(clicked_node)
                logger.log(f"  >>> ВИДІЛИЛИ '{clicked_node.name}'")
            
            logger.log_state("selected_nodes_after", [n.name for n in self.selected_nodes])
            self.redraw_tree()
        else:
            # Клік по пустому місцю - починаємо прямокутне виділення
            logger.log("  >>> КЛІК ПО ПУСТОМУ - ПОЧАТОК ПРЯМОКУТНОГО ВИДІЛЕННЯ")
            self.is_selecting = True
            self.selection_start_x = x
            self.selection_start_y = y
    
    def on_left_drag(self, event):
        """Перетягування лівої кнопки: малювання прямокутника виділення"""
        if not self.is_selecting:
            return
        
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        # Видаляємо попередній прямокутник
        if self.selection_rect:
            self.canvas.delete(self.selection_rect)
        
        # Малюємо новий прямокутник виділення
        self.selection_rect = self.canvas.create_rectangle(
            self.selection_start_x, self.selection_start_y,
            x, y,
            outline='#FFD700',  # Золотий колір
            width=2,
            dash=(5, 5),  # Пунктирна лінія
            fill='',  # Без заливки (прозорий)
            tags="selection_rect"
        )
    
    def on_left_release(self, event):
        """Відпускання лівої кнопки: завершення виділення"""
        if self.is_selecting:
            x = self.canvas.canvasx(event.x)
            y = self.canvas.canvasy(event.y)
            
            logger.log_event("RECTANGLE_SELECTION",
                           start_x=self.selection_start_x,
                           start_y=self.selection_start_y,
                           end_x=x, end_y=y)
            
            # Знаходимо мінімальні та максимальні координати
            min_x = min(self.selection_start_x, x)
            max_x = max(self.selection_start_x, x)
            min_y = min(self.selection_start_y, y)
            max_y = max(self.selection_start_y, y)
            
            logger.log_state("selection_bounds", f"x:[{min_x}, {max_x}], y:[{min_y}, {max_y}]")
            
            # Знаходимо всі ноди в межах прямокутника
            selected_in_rect = []
            all_nodes = self._get_all_nodes()
            
            for node in all_nodes:
                # Координати ноди з урахуванням масштабу
                node_x = node.x_pos * self.scale
                node_y = node.y_pos * self.scale
                node_w = node.width * self.scale
                node_h = node.height * self.scale
                
                # Перевіряємо чи нода перетинається з прямокутником
                if (node_x < max_x and node_x + node_w > min_x and
                    node_y < max_y and node_y + node_h > min_y):
                    selected_in_rect.append(node)
            
            logger.log_state("nodes_in_rect", [n.name for n in selected_in_rect])
            
            # Оновлюємо виділені ноди
            if selected_in_rect:
                # Додаємо нові виділені ноди (не перезаписуємо, а додаємо)
                for node in selected_in_rect:
                    if node not in self.selected_nodes:
                        self.selected_nodes.append(node)
                logger.log(f"  >>> ВИДІЛЕНО {len(selected_in_rect)} НОД ПРЯМОКУТНИКОМ")
            
            # Видаляємо прямокутник виділення
            if self.selection_rect:
                self.canvas.delete(self.selection_rect)
                self.selection_rect = None
            
            self.is_selecting = False
            self.redraw_tree()
    
    def on_right_click(self, event):
        """Права кнопка - зняття виділення або переміщення root"""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        logger.log_event("RIGHT_CLICK", x=x, y=y)
        
        # Спочатку знімаємо виділення
        if self.selected_nodes:
            logger.log(f"  Знімаємо виділення з {len(self.selected_nodes)} нод")
            self.selected_nodes.clear()
            self.redraw_tree()
        
        # Потім перевіряємо чи це root для перетягування
        items = self.canvas.find_overlapping(x, y, x, y)
        for item in items:
            tags = self.canvas.gettags(item)
            if f"node_{id(self.root_node)}" in tags:
                self.drag_node = self.root_node
                self.drag_start_x = x
                self.drag_start_y = y
                break
    
    def on_drag_motion(self, event):
        """Процес перетягування"""
        if self.drag_node:
            x = self.canvas.canvasx(event.x)
            y = self.canvas.canvasy(event.y)
            
            # Оновлюємо offset
            dx = x - self.drag_start_x
            dy = y - self.drag_start_y
            
            self.offset_x += dx
            self.offset_y += dy
            
            self.drag_start_x = x
            self.drag_start_y = y
            
            # Перемальовуємо
            self.redraw_tree()
    
    def on_drag_end(self, event):
        """Кінець перетягування"""
        self.drag_node = None
    
    def on_pan_start(self, event):
        """Початок переміщення камери (коліщко миші)"""
        self.is_panning = True
        self.drag_start_x = self.canvas.canvasx(event.x)
        self.drag_start_y = self.canvas.canvasy(event.y)
        self.canvas.config(cursor="fleur")  # Курсор переміщення
    
    def on_pan_motion(self, event):
        """Процес переміщення камери"""
        if self.is_panning:
            x = self.canvas.canvasx(event.x)
            y = self.canvas.canvasy(event.y)
            
            # Оновлюємо offset камери
            dx = x - self.drag_start_x
            dy = y - self.drag_start_y
            
            self.offset_x += dx
            self.offset_y += dy
            
            self.drag_start_x = x
            self.drag_start_y = y
            
            # Перемальовуємо
            self.redraw_tree()
    
    def on_pan_end(self, event):
        """Кінець переміщення камери"""
        self.is_panning = False
        self.canvas.config(cursor="")
    
    def on_zoom(self, event):
        """Масштабування при прокручуванні коліщка"""
        # Визначаємо напрямок прокручування
        if event.num == 5 or event.delta < 0:
            # Zoom out
            scale_factor = self.zoom_out_factor
        elif event.num == 4 or event.delta > 0:
            # Zoom in
            scale_factor = self.zoom_in_factor
        else:
            return
        
        # Обмежуємо масштаб
        new_scale = self.scale * scale_factor
        if self.zoom_min <= new_scale <= self.zoom_max:
            # Отримуємо позицію миші відносно canvas
            mouse_x = self.canvas.canvasx(event.x)
            mouse_y = self.canvas.canvasy(event.y)
            
            # Зберігаємо точку під мишею (zoom to cursor)
            self.offset_x = mouse_x - (mouse_x - self.offset_x) * scale_factor
            self.offset_y = mouse_y - (mouse_y - self.offset_y) * scale_factor
            
            self.scale = new_scale
            
            # Оновлюємо індикатор масштабу
            zoom_percent = int(self.scale * 100)
            self.zoom_label.config(text=f"Zoom: {zoom_percent}%")
            
            self.redraw_tree()
    
    def on_node_toggle(self, node):
        """Обробник кліку на кнопці ноди"""
        node.toggle_expand()
        self.redraw_tree()
    
    def expand_all_nodes(self):
        """Розгортає всі ноди"""
        expand_all(self.root_node)
        self.redraw_tree()
    
    def collapse_all_nodes(self):
        """Згортає всі ноди (корінь залишається розгорнутим)"""
        collapse_all(self.root_node)
        self.root_node.expanded = True
        self.redraw_tree()
    
    def reset_camera(self):
        """Скидає камеру до початкового стану"""
        self.offset_x = 0
        self.offset_y = 0
        self.scale = 1.0
        self.zoom_label.config(text="Zoom: 100%")
        self.redraw_tree()
    
    def fit_all(self):
        """Центрує камеру щоб всі ноди (або виділені) були видимі (F)"""
        logger.log_event("FIT_ALL_START", 
                        selected_count=len(self.selected_nodes),
                        current_scale=self.scale,
                        current_offset_x=self.offset_x,
                        current_offset_y=self.offset_y)
        
        # Зберігаємо поточний стан на випадок помилки
        saved_offset_x = self.offset_x
        saved_offset_y = self.offset_y
        saved_scale = self.scale
        
        try:
            # Отримуємо розміри canvas
            self.canvas.update_idletasks()
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()
            
            if canvas_width < 10:
                canvas_width = 1200
            if canvas_height < 10:
                canvas_height = 800
            
            logger.log_state("canvas_size", f"{canvas_width}x{canvas_height}")
            
            # Ефективний розмір canvas (з урахуванням глобального margin)
            effective_width = max(100, canvas_width - 2 * self.CANVAS_MARGIN)
            effective_height = max(100, canvas_height - 2 * self.CANVAS_MARGIN)
            
            logger.log_state("effective_canvas_size", f"{effective_width}x{effective_height} (margin={self.CANVAS_MARGIN})")
            
            # Якщо є виділені ноди, центруємо тільки на них, інакше на всіх
            if self.selected_nodes:
                all_nodes = self.selected_nodes[:]
                logger.log_state("focusing_on", f"{len(all_nodes)} selected nodes")
            else:
                all_nodes = []
                self._collect_all_nodes(self.root_node, all_nodes)
                logger.log_state("focusing_on", f"{len(all_nodes)} all visible nodes")
            
            if not all_nodes:
                logger.log("  >>> НЕМАЄ НОД ДЛЯ ФОКУСУВАННЯ")
                return
            
            # ВАЖЛИВО: Використовуємо ПОТОЧНІ позиції нод (які вже розраховані)
            # Знаходимо bounding box всіх нод (координати вже з урахуванням поточного layout)
            min_x = min(node.x_pos for node in all_nodes)
            max_x = max(node.x_pos + node.width for node in all_nodes)
            min_y = min(node.y_pos for node in all_nodes)
            max_y = max(node.y_pos + node.height for node in all_nodes)
            
            logger.log_state("current_node_positions", f"min_x={min_x:.1f}, max_x={max_x:.1f}, min_y={min_y:.1f}, max_y={max_y:.1f}")
            
            # Розміри bounding box
            tree_width = max_x - min_x
            tree_height = max_y - min_y
            
            logger.log_state("tree_size", f"{tree_width}x{tree_height}")
            
            # Для однієї ноди або малого дерева - використовуємо фіксований масштаб
            if len(all_nodes) == 1 or tree_width < 10 or tree_height < 10:
                logger.log("  >>> ОДНА НОДА АБО МАЛЕ ДЕРЕВО - ВИКОРИСТОВУЄМО ФІКСОВАНИЙ МАСШТАБ")
                optimal_scale = 1.0
            else:
                # Розраховуємо оптимальний масштаб для ЕФЕКТИВНОГО розміру (з padding)
                scale_x = (effective_width * self.fit_padding) / tree_width if tree_width > 0 else 1.0
                scale_y = (effective_height * self.fit_padding) / tree_height if tree_height > 0 else 1.0
                
                # Беремо менший масштаб щоб все вмістилось
                optimal_scale = min(scale_x, scale_y, self.zoom_max)
                optimal_scale = max(optimal_scale, self.zoom_min)
                
                logger.log_state("calculated_scales", f"scale_x={scale_x:.3f}, scale_y={scale_y:.3f}, optimal={optimal_scale:.3f}")
            
            # Центр дерева (або виділених нод) - В ПОТОЧНИХ КООРДИНАТАХ
            tree_center_x = (min_x + max_x) / 2
            tree_center_y = (min_y + max_y) / 2
            
            logger.log_state("tree_center_BEFORE_offset", f"({tree_center_x:.1f}, {tree_center_y:.1f})")
            
            # Центр canvas
            canvas_center_x = canvas_width / 2
            canvas_center_y = canvas_height / 2
            
            logger.log_state("canvas_center", f"({canvas_center_x:.1f}, {canvas_center_y:.1f})")
            
            # ВАЖЛИВО: Розраховуємо НОВИЙ offset враховуючи що в redraw_tree() 
            # позиції будуть: start = базова_поз + offset
            # Тому треба врахувати поточний offset в координатах нод
            
            # Поточні координати нод вже включають старий offset
            # Але нам треба щоб після redraw_tree() з НОВИМ offset нода була в центрі
            
            # Формула для redraw_tree():
            # node_position = base_position + offset
            # Ми хочемо щоб: tree_center * scale = canvas_center
            # base_position визначається в redraw_tree() (start_x, start_y)
            
            # Знаходимо базові позиції (без offset) - з урахуванням margin
            if self.is_vertical:
                base_start_x = self.CANVAS_MARGIN
                base_start_y = canvas_height / 2
            else:
                base_start_x = canvas_width / 2
                base_start_y = self.CANVAS_MARGIN
            
            # Віднімаємо поточний offset щоб отримати базові координати нод
            base_tree_center_x = tree_center_x - self.offset_x
            base_tree_center_y = tree_center_y - self.offset_y
            
            logger.log_state("base_tree_center", f"({base_tree_center_x:.1f}, {base_tree_center_y:.1f})")
            
            # Тепер розраховуємо новий offset щоб базовий центр + offset * scale = canvas_center
            # canvas_center = (base_tree_center + offset) * scale
            # canvas_center / scale = base_tree_center + offset
            # offset = canvas_center / scale - base_tree_center
            
            self.offset_x = (canvas_center_x / optimal_scale) - base_tree_center_x
            self.offset_y = (canvas_center_y / optimal_scale) - base_tree_center_y
            
            logger.log_state("new_offset", f"({self.offset_x:.1f}, {self.offset_y:.1f})")
            
            # Встановлюємо масштаб
            self.scale = optimal_scale
            
            # Оновлюємо індикатор
            zoom_percent = int(self.scale * 100)
            self.zoom_label.config(text=f"Zoom: {zoom_percent}%")
            
            logger.log("  >>> FIT_ALL SUCCESSFUL")
            
            # Перемальовуємо
            self.redraw_tree()
            
        except Exception as e:
            logger.log(f"  !!! ERROR IN FIT_ALL: {e}")
            logger.log_stack()
            # Відновлюємо попередній стан
            self.offset_x = saved_offset_x
            self.offset_y = saved_offset_y
            self.scale = saved_scale
            self.redraw_tree()
    
    def _collect_all_nodes(self, node, result):
        """Рекурсивно збирає всі видимі ноди"""
        result.append(node)
        if node.expanded and node.children:
            for child in node.children:
                self._collect_all_nodes(child, result)
    
    def _get_all_nodes(self):
        """Отримати всі видимі ноди як список"""
        result = []
        self._collect_all_nodes(self.root_node, result)
        return result
    
    def on_key_press(self, event):
        """Обробник натискання клавіш (незалежно від розкладки)"""
        if event.keycode == 70:  # F key (працює на всіх розкладках)
            self.fit_all()
    
    def run(self):
        """Запускає головний цикл"""
        self.window.mainloop()




# ==================== MAIN ====================
def main():
    """Запуск візуалізатора дерева"""
    print("=" * 60)
    print("🌳 TREE VISUALIZER")
    print("=" * 60)
    
    # ==================== КОНФІГУРАЦІЯ ====================
    CONFIG = {
        # Вікно
        'window_title': 'Tree Visualizer',
        'window_size': '1200x800',
        'window_bg': '#2d2d2d',
        
        # Canvas
        'canvas_margin': 80,  # Відступи від країв canvas (px)
        
        # Ноди
        'node': {
            'width': 150,
            'height': 60,
        },
        
        # Layout
        'layout': {
            'level_spacing': 200,  # Відстань між рівнями дерева
            'node_spacing': 20,     # Відстань між нодами на одному рівні
        },
        
        # Камера / Zoom
        'zoom_min': 0.1,           # Мінімальний масштаб (10%)
        'zoom_max': 5.0,           # Максимальний масштаб (500%)
        'zoom_in_factor': 1.1,     # Коефіцієнт збільшення
        'zoom_out_factor': 0.9,    # Коефіцієнт зменшення
        'fit_padding': 0.85,       # Відступи при fit_all (85% екрана)
        
        # Кольори (Edit Jump Zone style)
        'colors': {
            'bg': '#2d2d2d',
            'node_bg': '#3a3a3a',
            'node_border': '#5c8cc4',
            'node_text': '#ffffff',
            'button_bg': '#4a4a4a',
            'button_text': '#d0d0d0',
            'button_hover': '#6c9cd4',
            'button_border': '#5c8cc4',
            'line': '#4a4a4a',
            'accent': '#5c8cc4',
        },
    }
    
    # Завантажуємо дерево
    try:
        root = DataLoader.load_from_json('tree_data.json')
        print(f"✓ Дерево завантажено з tree_data.json")
    except FileNotFoundError:
        print("✗ Файл tree_data.json не знайдено!")
        return
    except Exception as e:
        print(f"✗ Помилка завантаження: {e}")
        return
    
    # Застосовуємо розміри нод з конфігурації
    def apply_node_size(node, width, height):
        node.width = width
        node.height = height
        for child in node.children:
            apply_node_size(child, width, height)
    
    apply_node_size(root, CONFIG['node']['width'], CONFIG['node']['height'])
    
    # Статистика
    total_nodes = root.count_nodes()
    max_depth = root.get_depth()
    print(f"✓ Вузлів: {total_nodes}")
    print(f"✓ Глибина: {max_depth}")
    print("=" * 60)
    print("🚀 Запуск GUI...")
    print("   - Vertical Layout: Root зверху, діти вниз")
    print("   - Horizontal Layout: Root зліва, діти вправо")
    print("   - Клік на (X) (Y) - розгорнути/згорнути")
    print()
    print("📷 КАМЕРА:")
    print("   - Коліщко миші (затиснути) - переміщення камери")
    print("   - Прокрутка коліщка - масштабування (zoom)")
    print("   - Права кнопка - зняття виділення / переміщення root")
    print("   - Клавіша F - центрування (на виділених або всіх нодах)")
    print()
    print("🖱️ ВИДІЛЕННЯ:")
    print("   - Лівий клік на ноді - виділити/зняти виділення")
    print("   - Drag по пустому (ліва кнопка) - прямокутне виділення")
    print("   - Права кнопка - зняти всі виділення")
    print("=" * 60)
    
    # Початковий стан: тільки корінь розгорнутий
    root.expanded = True
    
    # Запускаємо візуалізатор з конфігурацією
    visualizer = TreeVisualizer(root, config=CONFIG)
    visualizer.run()


if __name__ == "__main__":
    main()
