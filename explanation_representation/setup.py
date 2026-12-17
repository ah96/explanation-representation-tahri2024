from glob import glob

from setuptools import find_packages, setup

package_name = "explanation_representation"

setup(
    name=package_name,
    version="1.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        *[(f"share/{package_name}/data/{folder}", glob(f"data/{folder}/*.csv"))
          for folder in ("library", "office", "studies")],
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
        ("share/" + package_name + "/rviz", glob("rviz/*.rviz")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Amar Halilovic",
    maintainer_email="amar.halilovic@uni-ulm.de",
    description="Visual and textual explanations of a robot's navigation.",
    license="MIT",
    extras_require={"test": ["pytest"]},
    entry_points={"console_scripts": [
        "evaluate_studies = explanation_representation.evaluate_studies:main",
        "explanation_node = explanation_representation.node:main",
    ]},
)
