"""Run a single pixel export through the CLI without importing the UI or a renderer."""
import json
from pathlib import Path
import tempfile
from uuid import uuid4

from studio_jobs import Worker
from .engine import ROOT, output_folder
from .ships import validate_scale

from studio_i18n import tr


class PixelJob(Worker):
    def __init__(self, action, folder, model, args):
        self.action, self.folder, self.model = action, folder, model
        # Studio can pass a numeric sheet scale and angle when returning to the same view.
        argv = [str(value) if isinstance(value, (int, float)) else value for value in args]
        log = folder / 'pixel.log'
        if action in ('stack', 'stack-pack'):
            log = ROOT / 'out/pixel/stack_logs' / f'{action}-{uuid4().hex}.log'
        log.parent.mkdir(exist_ok=True, parents=True)
        self.launch([ROOT / 'shipkit.py', 'pixel', action, *argv], log, tr('Preparing'))

    def discard_stack_log(self):
        """Only after Studio has accepted the result. Failed and cancelled jobs keep diagnostics."""
        if self.action in ('stack', 'stack-pack') and not self.cancelled and self.process.returncode == 0:
            try:
                self.log.unlink(missing_ok=True)
            except OSError:
                pass  # An open diagnostic must not turn success into a failed export.

    @classmethod
    def start(cls, action, destination, *, data=None, model=None, directions=None, mpp=None,
              projection='top', sheet=None, angle=0, quality='standard', alternate=None):
        if action in ('ships', 'stack', 'stack-pack'):
            if not model:
                raise ValueError(tr('Build a ship or choose a GLB file first.'))
            if not model.is_file():
                raise FileNotFoundError(tr('GLB file not found.\n{0}', model))
            validate_scale(directions if action == 'ships' else 1, mpp)
        elif action not in ('bundle', 'editor', 'backdrop') or data is None:
            raise ValueError(tr('Check the planet settings and task.'))
        if action == 'stack':
            cache = ROOT / 'out/pixel/stack_cache'
            args = [model, '--out', cache, '--mpp', mpp, '--angle', angle, '--view', '--quality', quality]
            for path in (sheet, alternate):
                if path:
                    args.extend(['--sheet', path])
            return cls(action, cache, model, args)
        parent = output_folder(destination)
        parent.mkdir(parents=True, exist_ok=True)
        if action == 'stack-pack':
            from .delivery import unique_folder
            folder = unique_folder(parent, 'stack-' + model.stem)
            args = [model, '--out', folder, '--mpp', mpp, '--quality', quality]
            if sheet:
                args.extend(['--sheet', sheet])
            return cls(action, folder, model, args)
        folder = Path(tempfile.mkdtemp(prefix=action + '_', dir=parent))
        if action == 'ships':
            args = [model, '--out', folder, '--directions', directions, '--mpp', mpp]
            if projection != 'top':
                args.extend(['--projection', projection])
        else:
            source = folder / 'source.spec.json'
            source.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf8')
            args = [source, '--out', folder] if action == 'editor' else [source, folder, 'planet']
        return cls(action, folder, model, args)

    def result(self):
        super().result()
        if self.action == 'stack':
            from .stack import preview_angle
            self.angle = preview_angle(self.log.read_text('utf8', errors='replace'))
        elif self.action != 'editor':
            name = self.model.stem if self.model else 'planet'
            scene = self.folder / f'{name}.tscn'
            if not scene.is_file():
                raise FileNotFoundError(scene)
