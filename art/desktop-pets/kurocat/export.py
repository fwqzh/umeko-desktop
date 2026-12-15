"""Export the original KuroCat's licensed, data-only v1 appearance ZIP."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ASSETS = Path(__file__).resolve().parents[3] / 'umeko-plugins/desktop-pet/assets/kurocat'


def export(output):
    manifest = json.loads((ASSETS / 'pet.json').read_text(encoding='utf-8'))
    manifest.update(id='kurocat-companion', name='KuroCat · 黑猫',
                    attribution={'source': 'https://github.com/qianyiai/KuroCat',
                                 'revision': '97bb22b018258261e760a9103b24315905152ca4',
                                 'license': (ASSETS / 'LICENSE').read_text(encoding='utf-8')})
    # Keep the licence in pet.json as well: v1 importers retain only manifest and images.
    files = {'pet.json': json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8'),
             'LICENSE': (ASSETS / 'LICENSE').read_bytes()}
    for filename in sorted(set(manifest['states'].values())):
        files[filename] = (ASSETS / filename).read_bytes()
    with ZipFile(output, 'w') as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    export(parser.parse_args().output)
