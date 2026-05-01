import enum
import json
import random
from tkinter import *
from tkinter.colorchooser import askcolor
from tkinter.filedialog import asksaveasfilename, askopenfilename


class Form(enum.Enum):
    Oval = enum.auto()
    Rectangle = enum.auto()
    Line = enum.auto()


class Command:
    def do(self):
        raise NotImplementedError

    def undo(self):
        raise NotImplementedError

    def serialize(self):
        raise NotImplementedError

    @classmethod
    def deserialize(cls, **kwargs):
        raise NotImplementedError


class CommandHistory:
    def __init__(self):
        self.history = []

    def push(self, command: Command):
        self.history.append(command)
        command.do()

    def pop(self):
        if self.history:
            self.history.pop(-1).undo()

    def serialize(self, file):
        shot = []
        for line in self.history:
            shot.append(line.serialize())
        with open(file, 'w') as savefile:
            json.dump(shot, savefile)

    def deserialize(self, canvas, file):
        with open(file, 'r') as loadfile:
            lines = json.load(loadfile)
        for line in lines:
            self.push(shapes[Form(line['form'])](canvas, line['coords'], **line['parameters']))


class ShapeCommand(Command):
    form: Form

    def __init__(self, canvas: Canvas, coords, **parameters):
        self.canvas = canvas
        self.coords = coords
        self.parameters = parameters
        self.id = None

    def undo(self):
        self.canvas.delete(self.id)
        self.id = None

    def serialize(self):
        return {'form': self.form.value, 'coords': self.coords, 'parameters': self.parameters}


class DrawRectangle(ShapeCommand):
    form = Form.Rectangle

    def do(self):
        self.id = self.canvas.create_rectangle(self.coords, **self.parameters)


class DrawOval(ShapeCommand):
    form = Form.Oval

    def do(self):
        self.id = self.canvas.create_oval(self.coords, **self.parameters)


class DrawLine(ShapeCommand):
    form = Form.Line

    def do(self):
        self.id = self.canvas.create_line(self.coords, **self.parameters)


shapes = {Form.Line: DrawLine, Form.Oval: DrawOval, Form.Rectangle: DrawRectangle}


class App:
    def __init__(self):
        self.root = Tk()
        self.canvas = Canvas(width=1000, height=1000, bg='lightgrey')
        mainframe = Frame(self.root)
        mainframe.pack(side=RIGHT)
        self.width_scale = Scale(mainframe, from_=0, to=20, orient=HORIZONTAL)
        self.shape_var = IntVar()
        self.shape_var.set(0)
        
        Radiobutton(mainframe, text='line', variable=self.shape_var, value=0).pack()
        Radiobutton(mainframe, text='oval', variable=self.shape_var, value=1).pack()
        Radiobutton(mainframe, text='rectangle', variable=self.shape_var, value=2).pack()
        Button(mainframe, command=self.color, text='Цвет', width=10, height=2).pack()
        Button(mainframe, command=self.bgcolor, text=' Фон', width=10, height=2).pack()
        Button(mainframe, command=self.dash, text='Пунктир', width=10, height=2).pack()
        
        self.color_label = Label(self.root, fg='black')
        self.bg_color_label = Label(self.root, fg='black')
        self.line_label = Label(mainframe)
        self.linestyle_var = IntVar()
        self.linestyle_var.set(0)
        
        Radiobutton(mainframe, text='butt', variable=self.linestyle_var, value=0).pack()
        Radiobutton(mainframe, text='projecting', variable=self.linestyle_var, value=1).pack()
        Radiobutton(mainframe, text='round', variable=self.linestyle_var, value=2).pack()
        
        self.color_label.pack()
        self.bg_color_label.pack()
        self.width_scale.pack()
        self.line_label.pack()
        self.canvas.pack()

        self.canvas.bind('<B1-Motion>', self.leftclick)
        
        self.canvas.bind('<B1-ButtonRelease>', self.release)
        
        self.canvas.bind('<B3-Motion>', self.rightclick)
        
        self.canvas.bind('<B3-ButtonRelease>', self.clear_space)
        
        self.root.bind('<Control-z>', self.undo)
        self.root.bind('<Control-Z>', self.undo)
        
        self.root.bind('<Control-s>', self.save)
        self.root.bind('<Control-S>', self.save)
        
        self.root.bind('<Control-w>', self.load)
        self.root.bind('<Control-W>', self.load)
        
        self.root.bind('<Control-d>', self.clear)
        self.root.bind('<Control-D>', self.clear)

        self.dash_line = None
        self.color = 'black'
        self.dash_on = False
        self.line = []
        self.shape = []
        self.clear_shape = []
        self.preview = None
        self.line_story = CommandHistory()
        self.clear_objects = []

    def run(self):
        self.root.mainloop()

    def leftclick(self, event):
        if self.form is Form.Line:
            if not self.line:
                self.line.append((event.x, event.y))
            self.line.append((event.x, event.y))
            self.canvas.delete(self.preview)
            self.preview = self.canvas.create_line(*self.line, fill=self.color, width=self.width_scale.get(),
                                                   cap=self.linestyle, dash=self.dash_line)
        elif self.form is Form.Oval:
            self.shape.append((event.x, event.y))
            if len(self.shape) > 1:
                self.shape = [self.shape[0], self.shape[-1]]
                self.canvas.delete(self.preview)
                self.preview = self.canvas.create_oval(self.shape, fill=self.color)
        elif self.form is Form.Rectangle:
            self.shape.append((event.x, event.y))
            if len(self.shape) > 1:
                self.shape = [self.shape[0], self.shape[-1]]
                self.canvas.delete(self.preview)
                self.preview = self.canvas.create_rectangle(self.shape, fill=self.color)


    def disco(self):
         self.root.after(300, self.disco)
         color = f"#{random.randint(10, 99)}{random.randint(10, 99)}{random.randint(10, 99)}"
         self.canvas['bg'] = color

    def release(self, _):
        if self.form is Form.Line:
            newline = DrawLine(self.canvas, self.line, fill=self.color, width=self.width_scale.get(),
                               cap=self.linestyle, dash=self.dash_line)
            self.line_story.push(newline)
            self.line = []
            self.canvas.delete(self.preview)
        else:
            self.shape = [self.shape[0], self.shape[-1]]
            newshape = shapes[self.form](self.canvas, self.shape, fill=self.color)
            self.line_story.push(newshape)
            self.shape = []
            self.canvas.delete(self.preview)

    def color(self):
        color = askcolor(title='Выбор цвета')
        self.color_label.configure(fg=color[1])
        self.color = color[1]

    def bgcolor(self):
        color = askcolor(title='Выбор цвета')
        self.bg_color_label.configure(fg=color[1])
        self.canvas['bg'] = color[1]
        self.canvas.itemconfigure("bg", fill=self.canvas['bg'])

    def dash(self):
        self.dash_on = not self.dash_on
        if self.dash_on:
            self.dash_line = (1, 1)
        else:
            self.dash_line = None

    def clear(self, _):
        clearing = DrawRectangle(self.canvas, [(-10, -10), (self.canvas.winfo_width() + 10, self.canvas.winfo_height() + 10)], fill=self.canvas['bg'], width=0, tags='bg')
        self.line_story.push(clearing)
        self.clear_objects.append(clearing)

    def rightclick(self, event):
        self.clear_shape.append((event.x, event.y))
        if len(self.clear_shape) > 1:
            self.clear_shape = [self.clear_shape[0], self.clear_shape[-1]]
            self.canvas.delete(self.preview)
            self.preview = self.canvas.create_rectangle(self.clear_shape, fill=self.canvas['bg'], width=0)

    def clear_space(self, _):
        self.clear_shape = [self.clear_shape[0], self.clear_shape[-1]]
        newshape = shapes[Form.Rectangle](self.canvas, self.clear_shape, fill=self.canvas['bg'], width=0, tags='bg')
        self.line_story.push(newshape)
        self.clear_objects.append(newshape)
        self.clear_shape = []
        self.canvas.delete(self.preview)

    @property
    def linestyle(self):
        if self.linestyle_var.get() == 0:
            return 'butt'
        elif self.linestyle_var.get() == 1:
            return 'projecting'
        elif self.linestyle_var.get() == 2:
            return 'round'

    @property
    def form(self):
        if self.shape_var.get() == 0:
            return Form.Line
        elif self.shape_var.get() == 1:
            return Form.Oval
        elif self.shape_var.get() == 2:
            return Form.Rectangle

    def undo(self, _):
        self.line_story.pop()

    def save(self, _):
        file = asksaveasfilename()
        self.line_story.serialize(file)

    def load(self, _):
        file = askopenfilename()
        self.line_story.deserialize(self.canvas, file)


if __name__ == '__main__':
    app = App()
    app.run()
