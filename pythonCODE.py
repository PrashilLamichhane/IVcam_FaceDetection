import cv2
import time

# Try different serial import methods
try:
    import serial
    from serial.tools import list_ports

    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False
    print("WARNING: pyserial not available")

# Configuration
CAMERA_INDEX = 1  # 0 = laptop webcam, 1 = DroidCam/phone, 2 = second camera
SERIAL_PORT = "COM3"  # Auto-detected if possible
BAUD_RATE = 115200

# Load Haar Cascade for face detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')


def list_serial_ports():
    """List all available serial ports"""
    if SERIAL_AVAILABLE:
        ports = list_ports.comports()
        return [port.device for port in ports]
    return []


def open_serial_connection(port):
    """Try to open serial connection"""
    if not SERIAL_AVAILABLE:
        print("\n" + "=" * 50)
        print("ERROR: pyserial module not properly installed")
        print("=" * 50)
        print("\nTo fix, run:")
        print("  pip uninstall serial pyserial -y")
        print("  pip install pyserial")
        return None

    try:
        ser = serial.Serial(port, BAUD_RATE, timeout=1)
        time.sleep(2)
        return ser
    except Exception as e:
        print(f"Error opening {port}: {e}")
        return None


def send_to_esp32(ser, face_detected):
    """Send face detection status to ESP32 via serial"""
    if ser is None:
        return False

    try:
        if face_detected:
            ser.write(b'1\n')
        else:
            ser.write(b'0\n')
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False


def test_camera(index):
    """Test if camera at given index works"""
    cap = cv2.VideoCapture(index)
    if cap.isOpened():
        ret, frame = cap.read()
        cap.release()
        return ret and frame is not None
    return False


def find_camera():
    """Auto-detect available cameras"""
    print("\n[AUTO-DETECT] Scanning for cameras...")
    available = []

    for i in range(5):  # Check indices 0-4
        if test_camera(i):
            available.append(i)
            print(f"  ✓ Camera found at index {i}")

    return available


def main():
    print("=" * 60)
    print("    FACE DETECTION SYSTEM - NO IP REQUIRED!")
    print("=" * 60)

    # Setup serial connection for ESP32
    ser = None
    if SERIAL_AVAILABLE:
        print("\n[1/3] Scanning for ESP32...")
        available_ports = list_serial_ports()

        if available_ports:
            print(f"✓ Found {len(available_ports)} port(s): {available_ports}")

            if SERIAL_PORT in available_ports:
                ser = open_serial_connection(SERIAL_PORT)
            else:
                print(f"Trying first available: {available_ports[0]}")
                ser = open_serial_connection(available_ports[0])

            if ser:
                print("✓ ESP32 connected!")
            else:
                print("⚠ ESP32 connection failed (continuing without LED control)")
        else:
            print("⚠ No serial ports found (continuing without LED control)")
    else:
        print("\n⚠ pyserial not available - face detection only mode")
        print("Run: pip install pyserial")

    # Find and connect to camera
    print(f"\n[2/3] Connecting to camera...")

    # Try specified camera index first
    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():
        print(f"✗ Camera index {CAMERA_INDEX} not available")

        # Auto-detect cameras
        available_cameras = find_camera()

        if not available_cameras:
            print("\n✗ No cameras found!")
            print("\nTroubleshooting for phone camera:")
            print("  OPTION 1 - DroidCam (RECOMMENDED):")
            print("    1. Install DroidCam app on phone")
            print("    2. Install DroidCam Client on PC")
            print("    3. Connect phone via USB")
            print("    4. Use USB mode in DroidCam")
            print("    5. Set CAMERA_INDEX = 1 in script")
            print("\n  OPTION 2 - Use laptop webcam:")
            print("    Set CAMERA_INDEX = 0")
            print("\n  OPTION 3 - EpocCam (iPhone):")
            print("    1. Install EpocCam on iPhone")
            print("    2. Install EpocCam drivers on PC")
            print("    3. Connect via USB")
            if ser:
                ser.close()
            return

        # Try first available camera
        print(f"\nTrying camera at index {available_cameras[0]}...")
        cap = cv2.VideoCapture(available_cameras[0])

        if not cap.isOpened():
            print("✗ Failed to open camera")
            if ser:
                ser.close()
            return

    print(f"✓ Camera opened successfully!")

    # Get camera info
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"  Resolution: {width}x{height}")

    print("\n[3/3] Starting face detection...")
    print("=" * 60)
    print("✓ System ready! Press 'Q' to quit")
    print("=" * 60 + "\n")

    face_detected_last = False
    frame_count = 0

    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                print("✗ Failed to read frame")
                break

            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Detect faces
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.3,
                minNeighbors=5,
                minSize=(30, 30)
            )

            face_detected = len(faces) > 0

            # Send to ESP32 if status changed
            if face_detected != face_detected_last:
                if ser:
                    if send_to_esp32(ser, face_detected):
                        status = "🟢 ON" if face_detected else "⚫ OFF"
                        print(f"[Frame {frame_count}] Faces: {len(faces)} | LED: {status}")
                else:
                    print(f"[Frame {frame_count}] Faces detected: {len(faces)}")

                face_detected_last = face_detected

            # Draw rectangles around detected faces
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 3)
                cv2.putText(frame, "FACE", (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

            # Status overlay
            led_status = "ON" if face_detected else "OFF"
            if not ser:
                led_status = "N/A"

            cv2.putText(frame, f"Faces: {len(faces)}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.putText(frame, f"LED: {led_status}", (10, 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0) if face_detected else (255, 255, 255), 2)

            # Display frame
            cv2.imshow('Face Detection - Press Q to Quit', frame)
            frame_count += 1

            # Quit on 'q' press
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("\n\nStopping...")
    finally:
        if ser:
            print("Turning off LED...")
            send_to_esp32(ser, False)
            ser.close()
        cap.release()
        cv2.destroyAllWindows()
        print("\n✓ System stopped cleanly")


if __name__ == "__main__":
    main()