'''
Function:
    Implementation of Setup
Author:
    Zhenchao Jin
WeChat Official Account (微信公众号):
    Charles的皮卡丘
GitHub:
    https://github.com/CharlesPikachu/musicdl
'''
import musicdl
from setuptools import setup, find_packages


'''readme'''
with open('README.md', 'r', encoding='utf-8') as f:
    long_description = f.read()


'''setup'''
setup(
    name=musicdl.__title__,
    version=musicdl.__version__,
    description=musicdl.__description__,
    long_description=long_description,
    long_description_content_type='text/markdown',
    classifiers=[
        "License :: Free for non-commercial use",
        "Programming Language :: Python :: 3",
        "Intended Audience :: Developers",
        "Operating System :: OS Independent",
    ],
    author=musicdl.__author__,
    url=musicdl.__url__,
    author_email=musicdl.__email__,
    license=musicdl.__license__,
    license_files=("LICENSE",),
    packages=find_packages(),
    entry_points={'console_scripts': ['musicdl = musicdl.musicdl:MusicClientCMD']},
    install_requires=[lab.strip('\n') for lab in list(open('requirements.txt', 'r').readlines()) if lab.strip('\n')],
    zip_safe=False,
    python_requires=">=3.10",
    extras_require={
        "all": ["av>=17.0.0,<18", "curl-cffi>=0.14.0,<1", "nodejs-wheel>=24.14.0,<25", "pywidevine>=1.9.0,<2", "pycryptodomex>=3.23.0,<4", "pycryptodome>=3.23.0,<4", "orjson>=3.11.8,<4", "aigpy==2022.7.8.1", "ytmusicapi>=1.11.5,<2", "brotli>=1.0.9,<2", "faster-whisper>=1.2.1,<2", "pyfreeproxy>=0.4.0,<1", "Pillow>=12.2.0,<13"],
        "crypto": ["pycryptodomex>=3.23.0,<4", "pycryptodome>=3.23.0,<4"],
        "whisper": ["faster-whisper>=1.2.1,<2", "ctranslate2>=4.7.1,<5"],
    },
)