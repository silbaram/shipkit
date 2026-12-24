"""Copy large sheets in a cancellable worker and publish only the completed pack."""
from pathlib import Path
import sys
import tempfile

from pixels.delivery import copy_game_files, unique_folder
from pixels.engine import output_folder
from studio_jobs import Worker


class GameExport(Worker):
    def __init__(self, item, parent, logs):
        self.parent = output_folder(parent)
        label = item.name.replace(' ', '_')
        self.name = f'{item.kind}-{label}' + (f'-{item.seed}' if item.seed is not None else '')
        if self.parent.is_relative_to(item.folder.resolve()):
            raise ValueError('결과 폴더 밖에 있는 게임 프로젝트 폴더를 선택하세요.')
        self.parent.mkdir(parents=True, exist_ok=True)
        logs.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=self.parent, prefix='.shipkit-')
        self.stage = Path(self.temp.name) / 'pack'
        try:
            self.launch([Path(__file__).resolve(), item.kind, item.path, self.stage],
                        logs / 'delivery.log', '내보내기 준비 중')
        except BaseException:
            self.temp.cleanup()
            raise

    def result(self):
        super().result()
        target = unique_folder(self.parent, self.name)
        self.stage.rename(target)
        return target


if __name__ == '__main__':
    copy_game_files(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
