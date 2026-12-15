import tkinter as tk
from tkinter import ttk, messagebox
import graph_module

#Можно ещё добавить косметику: дневной/ночной режимы оформления, цветов, с цветами кнопок поиграться
#Можно ещё чёт подумать с UI-дизайном, например, на экране настроек и на экране меню, а то получилось немного по мотивам 2010г

#Легенда: статус -> (цвет, название)
#Удобнее будет сделать массивом и оттуда тягать нужное

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("КСОДД — статусы дорог")
        self.geometry("900x600")

        #mode_var: False = ввод машин/час, True = ввод готового коэффициента.
        #в .pyd метод set_use_intensity_mode(True) означает
        #"вес - уже готовый коэффициент" - согласовано с mode_var
        self.mode_var = tk.BooleanVar(value=False)
        self.graph = graph_module.Graph()
        self.graph.set_use_intensity_mode(self.mode_var.get())

        container = tk.Frame(self)
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (MainMenu, SettingsScreen, WorkScreen):
            f = F(container, self)
            self.frames[F] = f
            f.grid(row=0, column=0, sticky="nsew")
        self.show(MainMenu)

    def show(self, frame_class):
        self.frames[frame_class].tkraise()

class MainMenu(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#FAFAFA")
        tk.Label(self, text="КСОДД", font=("Segoe UI", 32, "bold"),
                 bg="#FAFAFA", fg="#263238").pack(pady=(80, 8))
        tk.Label(self, text="Классификация дорог по загруженности",
                 font=("Segoe UI", 12), bg="#FAFAFA",
                 fg="#546E7A").pack(pady=(0, 40))

        btn_frame = tk.Frame(self, bg="#FAFAFA")
        btn_frame.pack(expand=True)  #центрирует блок с кнопками

        for text, color, cmd in [
            ("Начать работу", "#1976D2", lambda: controller.show(WorkScreen)),
            ("Настройки", "#5C6BC0", lambda: controller.show(SettingsScreen)),
            ("Выйти", "#EF5350", controller.destroy),
        ]:
            tk.Button(btn_frame, text=text, font=("Segoe UI", 13, "bold"),
                      bg=color, fg="white",
                      activebackground=("#42A5F5" if color == "#1976D2" else color),
                      activeforeground="white", relief="flat", cursor="hand2",
                      width=22, pady=6, command=cmd).pack(pady=12)

class SettingsScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#FAFAFA")
        tk.Label(self, text="Настройки", font=("Segoe UI", 22, "bold"),
                 bg="#FAFAFA").pack(pady=(40, 20))

        tk.Label(self, text="Формат ввода загруженности дорог:",
                 font=("Segoe UI", 12), bg="#FAFAFA").pack(pady=(0, 12))

        #Флажки в строку: равноотстоят от центра экрана.
        row = tk.Frame(self, bg="#FAFAFA")
        row.pack()
        tk.Radiobutton(row, text="Интенсивность — n машин/час",
                       font=("Segoe UI", 11), bg="#FAFAFA",
                       variable=controller.mode_var, value=False,
                       command=controller.graph.set_use_intensity_mode(False)
                       ).pack(side="left", padx=30)
        tk.Radiobutton(row, text="Готовый коэффициент загруженности",
                       font=("Segoe UI", 11), bg="#FAFAFA",
                       variable=controller.mode_var, value=True,
                       command=controller.graph.set_use_intensity_mode(True)
                       ).pack(side="left", padx=30)

        tk.Button(self, text="Назад", font=("Segoe UI", 12, "bold"),
                  bg="#78909C", fg="white", activebackground="#90A4AE",
                  activeforeground="white", relief="flat", cursor="hand2",
                  padx=20, pady=6,
                  command=lambda: controller.show(MainMenu)).pack(pady=30)

class WorkScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#ECEFF1")
        self.controller = controller
        self.pending = []  #копилка форм для отправки в .pyd: [(from, to, weight, road_type), ...]

        #Легенда (сверху слева, поверх карты)

        #Зона карты

        #Каждая линия кликабельна: клик -> форма
        #Всплывающая форма (при нажатии на дорогу)
        #форма модальная: пока не закрыта - карта заблокирована

        #Удобнее как-то так: statuses = [(from, to, статус 0..4), ...] - данные для покраски линий
        #Нужна подсветка дороги как "заполненной" (до первого пересчёта)
        
        #Разом отправляем все накопленные дороги в .pyd
        #Нужна очистка локальной копии - pending, чтобы повторный клик не задвоил рёбра

        #Вершины при необходимости создаются на месте - без лишних вопросов
        #Нужна проверка на наличие данных - незачем отправлять пустоту в .pyd

        #Полупрозрачная кнопка "Рассчитать" в правом нижнем углу

if __name__ == "__main__":
    app = App()
    app.mainloop()