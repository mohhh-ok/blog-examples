"""resemble-perth 1.0.1 が使う pkg_resources.resource_filename の代わり。

pkg_resources は setuptools 82 で無くなり、82 より前の setuptools には脆弱性がある。
無いと PerthImplicitWatermarker が None になり、Chatterbox の読み込みが TypeError で止まる。
resemble-perth が pkg_resources を使わなくなったら消す。
"""

from importlib.resources import files


def resource_filename(package: str, resource: str) -> str:
    return str(files(package) / resource)
