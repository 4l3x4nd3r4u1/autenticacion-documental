"""Persistent local evidence, independent of the web framework."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException


def now():
    return datetime.now(timezone.utc).isoformat()


class Storage:
    def __init__(self, root):
        self.root = Path(root)
        for name in ('uploads', 'metadata', 'analysis'):
            (self.root / name).mkdir(parents=True, exist_ok=True, mode=0o700)

    @staticmethod
    def _id(value):
        if not re.fullmatch(r'[a-f0-9]{32}', value):
            raise HTTPException(404, 'Registro no encontrado')
        return value

    def _json_path(self, kind, key):
        return self.root / kind / (self._id(key) + '.json')

    def read(self, kind, key):
        path = self._json_path(kind, key)
        if not path.is_file():
            raise HTTPException(404, 'Registro no encontrado')
        return json.loads(path.read_text(encoding='utf-8'))

    def write(self, kind, key, obj):
        path = self._json_path(kind, key)
        tmp = path.with_suffix('.' + uuid4().hex + '.tmp')
        try:
            with open(tmp, 'x', encoding='utf-8') as fh:
                os.chmod(tmp, 0o600)
                json.dump(obj, fh, ensure_ascii=False, allow_nan=False)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)

    def list(self, kind):
        rows = [self.read(kind, p.stem) for p in (self.root / kind).glob('*.json') if re.fullmatch(r'[a-f0-9]{32}', p.stem)]
        return sorted(rows, key=lambda x: x['created_at'], reverse=True)

    def add(self, data, image, name, jpeg):
        key = uuid4().hex
        stored = key + ('.jpg' if jpeg else '.png')
        path = self.root / 'uploads' / stored
        meta = {'id': key, 'original_name': Path(name.replace('\\', '/')).name[:200], 'stored_name': stored,
                'width': image.shape[1], 'height': image.shape[0], 'size_bytes': len(data),
                'created_at': now(), 'status': 'Pendiente', 'file_url': f'/api/images/{key}/file'}
        try:
            path.write_bytes(data)
            os.chmod(path, 0o600)
            self.write('metadata', key, meta)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return meta

    def image_path(self, key):
        meta = self.read('metadata', key)
        path = self.root / 'uploads' / meta['stored_name']
        if not path.is_file():
            raise HTTPException(404, 'Fotografía no encontrada')
        return path

    def save_analysis(self, image_id, result):
        key = uuid4().hex
        result.update(analysis_id=key, image_id=image_id, created_at=now())
        self.write('analysis', key, result)
        meta = self.read('metadata', image_id)
        meta.update(status=result['status'], last_analysis_id=key, last_score=result['score'])
        self.write('metadata', image_id, meta)
        return result
