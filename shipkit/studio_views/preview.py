"""Canvas drawing and image lifetimes for the Studio previews."""
from dataclasses import dataclass
import tkinter as tk

from studio import Ship
import studio_compare as compare
from .widgets import ACCENT, FONT, LINE, MUTED, PANEL, WHITE, selected_part, title

from studio_i18n import tr


class ImageCache:
    """Keep the resized Tk images alive for a single view."""
    def __init__(self, root):
        self.root = root
        self.scaled = {}

    def clear(self):
        self.scaled.clear()

    def resize(self, source, size):
        """Resize Tk's RGBA image by copying rows and columns without requiring Pillow."""
        if size == source.width(): return source
        key = str(source)
        if key in self.scaled and self.scaled[key].width() == size:
            return self.scaled[key]
        n = source.width()
        temp = tk.PhotoImage(master=self.root, width=size, height=n)
        result = tk.PhotoImage(master=self.root, width=size, height=size)
        for i in range(size):
            j = int((i + .5) * n / size)
            self.root.tk.call(temp, 'copy', source, '-from', j, 0, j+1, n, '-to', i, 0)
        for i in range(size):
            j = int((i + .5) * n / size)
            self.root.tk.call(result, 'copy', temp, '-from', 0, j, size, j+1, '-to', 0, i)
        self.scaled[key] = result
        return result


@dataclass(frozen=True)
class PreviewState:
    last: Ship | None
    photo: tk.PhotoImage | None
    pinned: Ship | None
    fixed_photo: tk.PhotoImage | None
    busy: bool
    paired: bool
    same_scale: bool


class Preview:
    def __init__(self, canvas):
        self.canvas = canvas
        self.images = ImageCache(canvas)

    def draw(self, state: PreviewState):
        c = self.canvas
        c.delete('all')
        w, h = c.winfo_width(), c.winfo_height()
        x, y = w // 2, h // 2
        for i in range(x % 32, w, 32):
            c.create_line(i, 0, i, h, fill='#182636')
        for j in range(y % 32, h, 32):
            c.create_line(0, j, w, j, fill='#182636')
        for sx in (-1, 1):
            for sy in (-1, 1):
                a, b = x + sx*(x-18), y + sy*(y-18)
                c.create_line(a-12*sx, b, a, b, a, b-12*sy, fill='#52728d', width=2)
        if state.photo and state.paired:
            self.draw_pair(w, h, state)
            return
        if state.photo:
            side = min(480, w-36, h-68)
            if side > 0: c.create_image(x, y, image=self.images.resize(state.photo, side))
            row = state.last.row
            c.create_text(w-30, 32, anchor='e', fill=ACCENT, font=('Consolas', -14), text=state.last.filename)
            c.create_text(30, h-30, anchor='w', fill=MUTED, font=(FONT, -13), text=compare.weapons(row))
            c.create_text(w-30, h-30, anchor='e', fill=MUTED, font=('Consolas', -14),
                          text=f"{row['length_m']} m   /   {row['mb']} MB")
        elif state.last:
            c.create_text(x, y, fill=MUTED, font=(FONT, -15),
                          text=tr('Rendering preview…') if state.busy else tr('Select a view for the preview.'))
        else:
            self.blueprint(x, y-25)
            c.create_text(x, y+102, fill=WHITE, font=(FONT, -16, 'bold'),
                          text=tr('Building your first ship') if state.busy else tr('Build your first ship'))
            c.create_text(x, y+132, fill=MUTED, font=(FONT, -13),
                          text=tr('The preview appears here after verification.') if state.busy else
                          tr('Click Build ship or open Recent (Ctrl+O).'))
        c.create_text(30, 32, anchor='w', fill=MUTED, font=(FONT, -13, 'bold'),
                      text=tr('Pinned ship') if state.pinned else (tr('Selected ship') if state.last else tr('Preview')))

    def draw_pair(self, w, h, state: PreviewState):
        c, mid = self.canvas, w//2
        size = min(480, mid-20, h-155)
        if size < 1: return
        ships = (state.pinned, state.last)
        photos = (state.fixed_photo, state.photo)
        sizes = compare.frame_sizes([s.row for s in ships], size, state.same_scale,
                                    [photo.frame_m for photo in photos])
        c.create_line(mid, 20, mid, h-55, fill=LINE)
        for i, (ship, photo, side) in enumerate(zip(ships, photos, sizes)):
            x = mid * i + mid//2
            color = ACCENT if not i else '#9cc6ff'
            actual = selected_part(ship)
            if mid < 330: actual = actual.removesuffix(tr(' (auto)'))
            c.create_text(x, 31, fill=color, font=(FONT, -13, 'bold'),
                          text=(tr('Pinned') if not i else tr('Selected')) + tr('   /   Seed {0}', ship.design.seed)
                          + ('   /   ' + actual if actual else ''))
            c.create_text(x, 56, fill=WHITE, font=(FONT, -14, 'bold'), text=title(ship.design))
            c.create_image(x, h//2-6, image=self.images.resize(photo, side))
            c.create_text(x, h-80, fill=WHITE, width=mid-26, justify='center', font=(FONT, -13),
                          text=f"{ship.row['length_m']} m    /    " + compare.weapons(ship.row))
        diff = compare.changes(ships[0].spec, ships[1].spec)
        text = tr('Same mounts and parts    ·    Compare size  ›')
        if diff:
            locations = ', '.join(compare.POSITIONS.get(k, k) for k in list(diff)[:4])
            if len(diff) > 4: locations += tr(' and more')
            text = tr('Changed mounts · {0}    ·    {1}     Details  ›', len(diff), locations)
        c.create_rectangle(1, h-51, w-2, h-2, fill=PANEL, outline='', tags='diff')
        c.create_text(mid, h-26, text=text, fill=ACCENT, width=w-24, justify='center',
                      font=(FONT, -13, 'bold'), tags='diff')

    def blueprint(self, x, y):
        # A schematic for the empty viewport, distinct from the rendered ship.
        c = self.canvas
        for r in (72, 98):
            c.create_oval(x-r, y-r, x+r, y+r, outline='#2d485b')
        for s in (-1, 1):
            c.create_line(x+82*s, y, x+113*s, y, fill='#517488')
            c.create_line(x, y+82*s, x, y+113*s, fill='#517488')
            for pts in ([(0, -76), (13, -20), (20, 36), (11, 54), (0, 51)],
                        [(13, -20), (53, 28), (53, 45), (20, 31)],
                        [(53, 0), (60, 20), (60, 49), (53, 49)],
                        [(0, -27), (6, -4), (0, 5)]):
                c.create_polygon(*[(x+s*a, y+b) for a, b in pts], outline='#64cdbf', fill='#193948', width=1.5)
            c.create_line(x+5*s, y+60, x+12*s, y+60, fill=ACCENT, width=3)
