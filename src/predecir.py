"""Calcular scores y alertas a partir de un CSV de predictoras."""
import argparse
from pathlib import Path
import pandas as pd
from app import ServicioFinal


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entrada', type=Path, required=True)
    parser.add_argument('--salida', type=Path, required=True)
    args = parser.parse_args()
    if args.entrada.resolve() == args.salida.resolve():
        parser.error('La salida debe ser diferente de la entrada')
    servicio = ServicioFinal()
    x = pd.read_csv(args.entrada, keep_default_na=False)
    salida = servicio.predecir(x.to_dict(orient='records'))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(salida['resultados']).to_csv(args.salida, index=False)
    print(f"{salida['n']} participaciones, {salida['alertas']} alertas. {salida['nota']}")
