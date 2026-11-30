import os, re
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
import xacro
def generate_launch_description():
    pkg = get_package_share_directory('arm_description')
    # Robot modeli (yorum satirlari silinir, yoksa controller'lar acilmiyor)
    xacro_file = os.path.join(pkg, 'urdf', 'arm.urdf.xacro')
    robot_description = xacro.process_file(xacro_file).toxml()
    robot_description = re.sub(r'<!--.*?-->', '', robot_description, flags=re.S)
    # Fabrika ortami
    world = os.path.join(pkg, 'config', 'factory.world')
    if not os.path.exists(world):
        world = os.path.expanduser('~/arm_ws/src/arm_description/config/factory.world')
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
             os.path.join(get_package_share_directory('gazebo_ros'), 'launch', 'gazebo.launch.py')),
        launch_arguments={'world': world}.items()
    )
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
        output='screen'
    )
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description', '-entity', 'six_axis_arm'],
        output='screen'
    )
    joint_state_broadcaster = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster'],
        output='screen'
    )
    arm_controller = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['arm_controller'],
        output='screen'
    )
    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        spawn_entity,
        RegisterEventHandler(OnProcessExit(
             target_action=spawn_entity,
             on_exit=[joint_state_broadcaster, arm_controller]
        )),
    ])
