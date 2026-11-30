"""Joystick teleop node.

Reads "x,y,btn" lines (50 Hz) from the STM32 over a USB CDC serial port and
publishes 8 position commands (6 joint angles in rad + 2 finger positions in m)
to /arm_controller/commands.

The stick is treated like a velocity input: position += normalized_stick * SPEED * DT.
Pressing the stick button cycles through 4 modes (rising edge only).
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray

# ---- Tunable constants -------------------------------------------------
CENTER = 1900       # raw ADC value treated as "stick centered"
DEADZONE = 300      # raw units around CENTER that are ignored
SPEED = 1.0         # joint speed at full deflection (rad/s)
GRIP_SPEED = 0.04   # finger speed at full deflection (m/s)
DT = 0.02           # loop period (s), must match HAL_Delay(20) on the STM32

# Same limits as arm.urdf.xacro: joint1..joint6, finger_left, finger_right
LIMITS = [
    (-3.14, 3.14),    # joint1: base rotation
    (-1.57, 1.57),    # joint2: shoulder
    (-2.3, 2.3),      # joint3: elbow
    (-3.14, 3.14),    # joint4: wrist roll
    (-1.8, 1.8),      # joint5: wrist pitch
    (-3.14, 3.14),    # joint6: tool roll
    (0.0, 0.035),     # finger_left
    (0.0, 0.035),     # finger_right
]

# mode -> (index driven by stick X, index driven by stick Y or None)
MODES = {
    0: (0, 1),        # joint1 + joint2
    1: (2, 3),        # joint3 + joint4
    2: (4, 5),        # joint5 + joint6
    3: ('grip', None),  # gripper open/close
}
MODE_NAMES = {
    0: 'Mode 1: joint1 (base) + joint2 (shoulder)',
    1: 'Mode 2: joint3 (elbow) + joint4 (wrist roll)',
    2: 'Mode 3: joint5 (wrist pitch) + joint6 (tool roll)',
    3: 'Mode 4: gripper',
}


def normalize(raw, center=CENTER, deadzone=DEADZONE):
    """Map a raw ADC value to [-1, 1]; returns 0.0 inside the deadzone."""
    value = raw - center
    if abs(value) < deadzone:
        return 0.0
    return max(-1.0, min(1.0, value / 2000.0))


def clamp(value, low, high):
    return max(low, min(high, value))


class JoystickState:
    """Pure logic (no ROS), so it can be tested without a robot."""

    def __init__(self):
        self.positions = [0.0] * 8
        self.mode = 0
        self.last_btn = 0

    def update(self, x_raw, y_raw, btn):
        """Process one joystick sample. Returns True if the mode changed."""
        mode_changed = False
        # Edge detection: change mode only at the moment the button is pressed.
        if btn == 1 and self.last_btn == 0:
            self.mode = (self.mode + 1) % 4
            mode_changed = True
        self.last_btn = btn

        x_idx, y_idx = MODES[self.mode]
        nx, ny = normalize(x_raw), normalize(y_raw)

        if x_idx == 'grip':
            delta = nx * GRIP_SPEED * DT
            for i in (6, 7):
                low, high = LIMITS[i]
                self.positions[i] = clamp(self.positions[i] + delta, low, high)
        else:
            for idx, n in ((x_idx, nx), (y_idx, ny)):
                low, high = LIMITS[idx]
                self.positions[idx] = clamp(self.positions[idx] + n * SPEED * DT, low, high)
        return mode_changed


class JoystickTeleop(Node):
    def __init__(self):
        super().__init__('joystick_teleop')
        import serial  # imported here so JoystickState can be tested without pyserial

        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baudrate', 115200)
        port = self.get_parameter('port').value
        baud = self.get_parameter('baudrate').value

        self.ser = serial.Serial(port, baud, timeout=0.0)
        self.get_logger().info(f'Reading joystick from {port}')

        self.state = JoystickState()
        self.buffer = b''
        self.pub = self.create_publisher(Float64MultiArray, '/arm_controller/commands', 10)
        self.timer = self.create_timer(DT, self.tick)
        self.get_logger().info(MODE_NAMES[self.state.mode])

    def read_latest_line(self):
        """Return the newest complete line; older queued lines are dropped."""
        self.buffer += self.ser.read(self.ser.in_waiting or 1)
        if b'\n' not in self.buffer:
            return None
        *lines, self.buffer = self.buffer.split(b'\n')
        return lines[-1].decode(errors='ignore').strip()

    def tick(self):
        line = self.read_latest_line()
        if not line:
            return
        try:
            x_raw, y_raw, btn = (int(v) for v in line.split(','))
        except ValueError:
            return  # incomplete or corrupted line, skip it

        if self.state.update(x_raw, y_raw, btn):
            self.get_logger().info(MODE_NAMES[self.state.mode])

        msg = Float64MultiArray()
        msg.data = list(self.state.positions)
        self.pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = JoystickTeleop()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
