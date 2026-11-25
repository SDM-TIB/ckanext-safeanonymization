# -*- coding: utf-8 -*-
from setuptools import setup

setup(
    # To provide executable scripts, use entry points in preference to the
    # "scripts" keyword. Entry points provide cross-platform support and allow
    # pip to create the appropriate form of executable for the target platform.
    entry_points='''
        [ckan.plugins]
        safeanonymization=ckanext.safeanonymization.plugin:AnonymizationPlugin
    ''',
)
