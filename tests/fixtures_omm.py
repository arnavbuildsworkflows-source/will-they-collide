"""SYNTHETIC OMM CSV rows for tests. Not real orbits."""

HEADER = (
    "OBJECT_NAME,OBJECT_ID,EPOCH,MEAN_MOTION,ECCENTRICITY,INCLINATION,RA_OF_ASC_NODE,"
    "ARG_OF_PERICENTER,MEAN_ANOMALY,EPHEMERIS_TYPE,CLASSIFICATION_TYPE,NORAD_CAT_ID,"
    "ELEMENT_SET_NO,REV_AT_EPOCH,BSTAR,MEAN_MOTION_DOT,MEAN_MOTION_DDOT"
)


def row(cat_id=100001, epoch="2026-01-01T00:00:00.000000", n=14.3, raan=10.0, m=0.0, inc=74.0):
    return f"SYNTH,2000-001A,{epoch},{n},.001,{inc},{raan},0,{m},0,U,{cat_id},999,1,.0001,0,0"


def write(path, *rows):
    path.write_text("\n".join([HEADER, *rows]) + "\n")
    return path
