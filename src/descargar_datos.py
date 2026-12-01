"""Descargar las versiones públicas registradas y verificar su SHA-256."""
import argparse
import json
from pathlib import Path
import requests
from utilidades import sha

ROOT = Path(__file__).resolve().parents[1]


def descargar(fuente, root=ROOT):
    destino = Path(root)/fuente['path']
    if destino.exists():
        if sha(destino) != fuente['sha256']:
            raise ValueError('El archivo existente difiere del registrado: '+str(destino))
        print('Verificado:', destino)
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix('.csv.part')
    try:
        # El portal responde 418 al agente por defecto de requests.
        with requests.get(fuente['url'], stream=True, timeout=(15, 120),
                          headers={'User-Agent': 'Mozilla/5.0 (compatible; descarga-datos-abiertos)'}) as r:
            r.raise_for_status()
            with temporal.open('wb') as f:
                for bloque in r.iter_content(1024*1024):
                    if bloque: f.write(bloque)
        if sha(temporal) != fuente['sha256']:
            raise ValueError('La descarga no coincide con la versión usada; no se sustituye silenciosamente')
        temporal.replace(destino)
    finally:
        temporal.unlink(missing_ok=True)
    print('Descargado y verificado:', destino)
    return destino


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actual', action='store_true', help='Solo el reporte usado por notebooks 01–04')
    args = parser.parse_args()
    fuentes = json.loads((ROOT/'data/fuentes.json').read_text(encoding='utf-8'))
    externas = json.loads((ROOT/'data/fuentes_externas.json').read_text(encoding='utf-8'))
    for fuente in fuentes[-1:] if args.actual else fuentes + externas:
        descargar(fuente)
