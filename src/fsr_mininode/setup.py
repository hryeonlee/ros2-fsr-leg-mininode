from setuptools import setup

package_name = "fsr_mininode"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="hryeonlee",
    maintainer_email="293026422+hryeonlee@users.noreply.github.com",
    description="Hexapod FSR touchdown stop logic as ROS 2 Humble mini nodes",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "fsr_sensor_node = fsr_mininode.fsr_sensor_node:main",
            "leg_controller_node = fsr_mininode.leg_controller_node:main",
        ],
    },
)
