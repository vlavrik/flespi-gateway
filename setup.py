import re
from pathlib import Path

import setuptools

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setuptools.setup(
    name='flespi-gateway',
    version=re.search(r"__version__ = '([^']+)'", Path('flespi_gateway/__init__.py').read_text()).group(1),
    description='Python wrapper for the device endpoints of the flespi gateway REST API.',
    long_description=long_description,
    long_description_content_type="text/markdown",
    url='https://github.com/vlavrik/flespi-gateway',
    author='Vladimir Lavrik',
    author_email='lavrikvladimir@gmail.com',
    license='BSD-3-Clause',
    project_urls={
        'Documentation': 'https://flespi-gateway.readthedocs.io',
        'Source': 'https://github.com/vlavrik/flespi-gateway',
        'Issues': 'https://github.com/vlavrik/flespi-gateway/issues',
        'Changelog': 'https://github.com/vlavrik/flespi-gateway#changelog',
    },
    keywords=['flespi', 'telematics', 'gps', 'tracker', 'rest-api'],
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'Operating System :: OS Independent',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3 :: Only',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        'Programming Language :: Python :: 3.14',
        'Programming Language :: Python :: 3.15',
        'Topic :: Software Development :: Libraries :: Python Modules',
    ],
    packages=setuptools.find_packages(exclude=['tests', 'tests.*']),
    zip_safe=False,
    python_requires='>=3.9',
    install_requires=['requests>=2.28', 'urllib3>=1.26', 'tzdata; sys_platform == "win32"'],
    extras_require={
        'dev': ['pytest', 'python-dotenv', 'numpydoc'],
    },
)
