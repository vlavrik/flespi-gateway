import re
from pathlib import Path

import setuptools

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setuptools.setup(
    name='flespi-gateway',
    version=re.search(r"__version__ = '([^']+)'", Path('flespi_gateway/__init__.py').read_text()).group(1),
    description='The python wrapper of a gateway rest API of a flespi platform.',
    long_description=long_description,
    long_description_content_type="text/markdown",
    url='https://github.com/vlavrik/flespi-gateway',
    author='Vladimir Lavrik',
    author_email='lavrikvladimir@gmail.com',
    license='BSD 3-Clause "New" or "Revised" License',
    packages=setuptools.find_packages(exclude=['tests', 'tests.*']),
    zip_safe=False,
    python_requires='>=3.9',
    install_requires=['requests>=2.28', 'urllib3>=1.26', 'tzdata; sys_platform == "win32"'],
    extras_require={
        'dev': ['pytest', 'python-dotenv', 'numpydoc'],
    },
)
