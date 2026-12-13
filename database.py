import numpy as np

# Base de datos de componentes puros (Constantes de Antoine: P en mmHg, T en °C)
# Fuente: Perry's Chemical Engineers' Handbook / Poling
COMPONENTES = {
    "Benceno": {"A": 6.90565, "B": 1211.033, "C": 220.790, "Tb": 80.1},
    "Tolueno": {"A": 6.95464, "B": 1344.800, "C": 219.482, "Tb": 110.6},
    "Metanol": {"A": 8.08097, "B": 1582.271, "C": 239.726, "Tb": 64.7},
    "Agua": {"A": 8.07131, "B": 1730.630, "C": 233.426, "Tb": 100.0},
    "Etanol": {"A": 8.20417, "B": 1642.890, "C": 230.300, "Tb": 78.3},
    "n-Hexano": {"A": 6.87601, "B": 1171.170, "C": 224.410, "Tb": 68.7},
    "n-Heptano": {"A": 6.89677, "B": 1264.900, "C": 216.540, "Tb": 98.4},
    "Cloroformo": {"A": 6.95465, "B": 1170.966, "C": 226.232, "Tb": 61.2},
}

# Sistemas binarios preconfigurados (Componente más volátil, Componente menos volátil)
SISTEMAS_BINARIOS = {
    "Personalizado (Ingresar α manual)": None,
    "Benceno / Tolueno": ("Benceno", "Tolueno"),
    "n-Hexano / n-Heptano": ("n-Hexano", "n-Heptano"),
    "Metanol / Agua": ("Metanol", "Agua"),
    "Cloroformo / Benceno": ("Cloroformo", "Benceno"),
}


def presion_vapor(componente: str, T_celsius: float) -> float:
    """Calcula la presión de saturación en mmHg usando la ecuación de Antoine."""
    datos = COMPONENTES[componente]
    return 10 ** (datos["A"] - (datos["B"] / (T_celsius + datos["C"])))


def calcular_alpha_promedio(
    comp_ligero: str, comp_pesado: str, P_mmHg: float = 760.0
) -> tuple[float, float]:
    """Calcula la volatilidad relativa promedio geométrica entre el tope y el fondo

    a la presión de operación dada.
    Retorna: (alpha_promedio, temperatura_promedio_C)
    """
    # Estimación de temperaturas de ebullición a la presión de operación usando Antoine inverso
    d_lig = COMPONENTES[comp_ligero]
    d_pes = COMPONENTES[comp_pesado]

    T_tope = (d_lig["B"] / (d_lig["A"] - np.log10(P_mmHg))) - d_lig["C"]
    T_fondo = (d_pes["B"] / (d_pes["A"] - np.log10(P_mmHg))) - d_pes["C"]

    # Volatilidad relativa en el tope y en el fondo
    alpha_tope = presion_vapor(comp_ligero, T_tope) / presion_vapor(
        comp_pesado, T_tope
    )
    alpha_fondo = presion_vapor(comp_ligero, T_fondo) / presion_vapor(
        comp_pesado, T_fondo
    )

    # Media geométrica (estándar en diseño preliminar de McCabe-Thiele)
    alpha_prom = float(np.sqrt(alpha_tope * alpha_fondo))
    T_prom = float((T_tope + T_fondo) / 2.0)

    return round(alpha_prom, 4), round(T_prom, 2)

