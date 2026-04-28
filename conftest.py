"""
Root conftest — executes BEFORE pytest-django calls django.setup().

This file MUST live at the project root (next to manage.py), not inside
tests/.  pytest discovers root-level conftests and runs their
pytest_configure hook early enough to stub out GeoDjango before Django
initialises its app registry.
"""
import sys
from types import ModuleType
from unittest.mock import MagicMock


def _install_gis_stubs():
    """
    Replace every GDAL-dependent django.contrib.gis.* module with minimal
    stubs so that models using PointField can be imported and tested
    against plain PostgreSQL without a system GDAL library.
    """
    from django.db import models as djm

    # ── Real-looking PointField backed by JSONField ───────────────────────
    class PointField(djm.JSONField):
        geography = False
        srid = 4326

        def __init__(self, *args, **kwargs):
            kwargs.pop('srid', None)
            kwargs.pop('geography', None)
            kwargs.pop('dim', None)
            kwargs.setdefault('null', True)
            kwargs.setdefault('blank', True)
            super().__init__(*args, **kwargs)

    # Fake geo types
    class Point:
        def __init__(self, x=0.0, y=0.0, srid=4326):
            self.x, self.y, self.srid = x, y, srid

        def __iter__(self):
            return iter((self.x, self.y))

    class GEOSGeometry:
        def __init__(self, *a, **kw): pass

    class GDALException(Exception): pass

    # ── Helper: register a fake module ───────────────────────────────────
    def _mod(name, **attrs):
        m = ModuleType(name)
        m.__dict__.update(attrs)
        sys.modules[name] = m
        return m

    # ── GDAL ─────────────────────────────────────────────────────────────
    _mod('django.contrib.gis.gdal', GDALException=GDALException)
    _mod('django.contrib.gis.gdal.error', GDALException=GDALException)
    for sub in ('driver', 'datasource', 'prototypes', 'prototypes.ds',
                'raster', 'raster.source'):
        _mod(f'django.contrib.gis.gdal.{sub}')

    # ── GEOS ─────────────────────────────────────────────────────────────
    geos = _mod('django.contrib.gis.geos',
                GEOSGeometry=GEOSGeometry, Point=Point,
                GEOSException=Exception)
    _mod('django.contrib.gis.geos.point', Point=Point)
    _mod('django.contrib.gis.geos.geometry', GEOSGeometry=GEOSGeometry)
    _mod('django.contrib.gis.geos.collections')
    _mod('django.contrib.gis.geos.polygon')

    # ── Measure ──────────────────────────────────────────────────────────
    _mod('django.contrib.gis.measure',
         Distance=MagicMock(return_value=MagicMock()),
         Area=MagicMock())

    # ── Forms ────────────────────────────────────────────────────────────
    _mod('django.contrib.gis.forms')
    _mod('django.contrib.gis.forms.fields')
    _mod('django.contrib.gis.forms.widgets')

    # ── db.models.functions ──────────────────────────────────────────────
    _mod('django.contrib.gis.db.models.functions',
         Distance=MagicMock(), Area=MagicMock())

    # ── db.models.fields ─────────────────────────────────────────────────
    _mod('django.contrib.gis.db.models.fields',
         PointField=PointField,
         GeometryField=PointField,
         MultiPolygonField=PointField,
         BaseSpatialField=djm.JSONField)

    # ── db.models  (the one every models.py imports as gis_models) ───────
    db_models = _mod('django.contrib.gis.db.models')
    # Give it everything from django.db.models so code like
    # gis_models.Model, gis_models.CharField etc. still works.
    for attr in dir(djm):
        if not attr.startswith('__'):
            setattr(db_models, attr, getattr(djm, attr))
    db_models.PointField = PointField
    db_models.GeometryField = PointField
    db_models.MultiPolygonField = PointField

    # ── db ───────────────────────────────────────────────────────────────
    db_mod = _mod('django.contrib.gis.db', models=db_models)
    _mod('django.contrib.gis.db.backends')
    _mod('django.contrib.gis.db.backends.postgis')
    _mod('django.contrib.gis.db.backends.postgis.operations')

    # ── Top-level gis (must come after children are registered) ──────────
    gis = _mod('django.contrib.gis',
               db=db_mod, forms=sys.modules['django.contrib.gis.forms'],
               geos=geos, gdal=sys.modules['django.contrib.gis.gdal'],
               measure=sys.modules['django.contrib.gis.measure'])
    _mod('django.contrib.gis.utils')


# ── Install stubs immediately when this file is imported by pytest ────────────
# pytest discovers and imports root-level conftest.py during _preparse(),
# which runs BEFORE pytest-django's pytest_load_initial_conftests hook calls
# django.setup().  Module-level code here therefore runs in time.
_install_gis_stubs()
