"""Render one changed body off the UI thread. Only Studio publishes a completed edit."""
import json
from pathlib import Path
import sys
import tempfile

from pixels import orbits, systems
from pixels.engine import ROOT, output_folder
from pixels.output import destination
from studio_jobs import Worker

from studio_i18n import tr


class SystemJob(Worker):
    @classmethod
    def start(cls, folder, before, after, name, source=None):
        """Orbit-only edits and removals have no rendering step."""
        folder = output_folder(folder)
        orbits.check_tree(after)
        systems.check_target(folder, before)
        old = next((b for b in orbits.ordered(before) if b['name'] == name), None) if before else None
        body = next((b for b in orbits.ordered(after) if b['name'] == name), None)
        files, _ = systems.check_outputs(folder, old, body, source)
        reuse = bool(old and body and body['spec'] == old['spec'] and
                     all(destination(folder, p).is_file() for p in files))
        if not body or reuse:
            systems.publish(folder, after, old, body, source, before=before, reuse=reuse)
            return None
        return cls(folder, before, after, old, body, source)

    def __init__(self, folder, before, after, old, body, source):
        self.folder, self.before, self.after = folder, before, after
        self.old, self.body, self.source = old, body, source
        logs = ROOT / 'out' / 'pixel' / 'system_jobs'
        logs.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(dir=logs))
        settings = work / 'body.spec.json'
        settings.write_text(json.dumps(body['spec'], ensure_ascii=False), encoding='utf8')
        folder.mkdir(parents=True, exist_ok=True)
        # The render and final staging area share a volume, so even large sheets
        # can be installed with renames. Killing a render never touches live files.
        self.temp = tempfile.TemporaryDirectory(dir=folder, prefix='.render-')
        try:
            self.launch([Path(__file__).resolve(), settings, self.temp.name, body['name']],
                        work / 'system.log', tr('Preparing planet'))
        except BaseException:
            self.temp.cleanup()
            raise

    def result(self):
        super().result()
        systems.check_target(self.folder, self.before)
        systems.publish(self.folder, self.after, self.old, self.body, self.source,
                        before=self.before, prepared=Path(self.temp.name))


if __name__ == '__main__':
    from pixels.scenes import write_bundle
    from pixels.spec import read
    from pixels.engine import asset_name

    write_bundle(read(sys.argv[1]), Path(sys.argv[2]), asset_name(sys.argv[3]), shared_script=True)
