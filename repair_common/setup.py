from glob import glob

from setuptools import find_packages, setup

package_name = 'repair_common'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='B2',
    maintainer_email='team@example.com',
    description='공용 이름과 설정',
    license='Apache-2.0',
)
