import setuptools

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setuptools.setup(
    name='flespi-gateway',
    version='0.0.10',
    description='The python wrapper of a gateway rest API of a flespi platform.',
    long_description=long_description,
    long_description_content_type="text/markdown",
    url='https://github.com/vlavrik/flespi-gateway',
    author='Vladimir Lavrik',
    author_email='lavrikvladimir@gmail.com',
    license='BSD 3-Clause "New" or "Revised" License',
    packages=setuptools.find_packages(),
    zip_safe=False,
    python_requires='>=3.6',
    install_requires=['requests'],
    extras_require={
        'dev': ['pytest', 'python-dotenv', 'numpydoc'],
    },
)
