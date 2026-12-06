#!/usr/bin/env python3
import time
import math
from picamera2 import Picamera2
import mediapipe as mp
from pidog import Pidog

# PIDOG FINAL - HAND GESTURE CONTROL

MODEL_PATH = "hand_landmarker.task"
# True = PiDog physically performs commands
# False = recognition only
ENABLE_MOVEMENT = True
# Number of consecutive matching frames needed
# before accepting a gesture
REQUIRED_FRAMES = 3
# Minimum time between commands
COMMAND_COOLDOWN = 1.0
# MediaPipe confidence settings
DETECTION_CONFIDENCE = 0.30
PRESENCE_CONFIDENCE = 0.30
TRACKING_CONFIDENCE = 0.30

# Movement settings

MOVEMENT_SPEED = 80
MOVEMENT_STEPS = 2
def distance(a, b):
    return math.sqrt(
        (a.x - b.x) ** 2 +
        (a.y - b.y) ** 2
    )
def finger_extended(hand, tip, pip):
    wrist = hand[0]
    tip_distance = distance(
        hand[tip],
        wrist
    )
    pip_distance = distance(
        hand[pip],
        wrist
    )
    return tip_distance > pip_distance * 1.15
def thumb_extended(hand):
    wrist = hand[0]
    tip_distance = distance(
        hand[4],
        wrist
    )
    joint_distance = distance(
        hand[3],
        wrist
    )
    return tip_distance > joint_distance * 1.10

# GESTURE RECOGNITION

def recognize_gesture(hand):
    wrist = hand[0]
    thumb_tip = hand[4]
    index_tip = hand[8]
    # Determine which fingers are extended
    index = finger_extended(
        hand,
        8,
        6
    )
    middle = finger_extended(
        hand,
        12,
        10
    )
    ring = finger_extended(
        hand,
        16,
        14
    )
    pinky = finger_extended(
        hand,
        20,
        18
    )
    thumb = thumb_extended(
        hand
    )
    raised = sum([
        index,
        middle,
        ring,
        pinky
    ])
   
    # OPEN HAND -> SIT

    if raised == 4:
        return "SIT"

    # TWO FINGERS -> PUSHUPS

    if (
        index
        and middle
        and not ring
        and not pinky
    ):
        return "PUSHUPS"
   
    # THUMB ONLY
  
    if (
        thumb
        and not index
        and not middle
        and not ring
        and not pinky
    ):
        thumb_dx = (
            thumb_tip.x -
            wrist.x
        )
        thumb_dy = (
            thumb_tip.y -
            wrist.y
        )
        # Thumb should primarily point vertically
        if abs(thumb_dy) > abs(thumb_dx):
            # Thumbs up
            if thumb_dy < 0:
                return "TAILWAG"
            # Thumbs down
            else:
                return "GROWL"
    
    # INDEX FINGER ONLY
   
    if (
        index
        and not middle
        and not ring
        and not pinky
    ):
        dx = (
            index_tip.x -
            wrist.x
        )
        dy = (
            index_tip.y -
            wrist.y
        )
        
        # Vertical direction
      
        if abs(dy) > abs(dx):
            # Index pointing UP
            if dy < 0:
                return "FORWARD"
            # Index pointing DOWN
            else:
                return "LAYDOWN"
       
        # Horizontal direction
    
        else:
            # Index pointing LEFT
            if dx < 0:
                return "LEFT"
            # Index pointing RIGHT
            else:
                return "RIGHT"
  
    # FIST -> STOP
   
    if (
        raised == 0
        and not thumb
    ):
        return "STOP"
    return "UNKNOWN"

# PIDOG ACTIONS

def execute_command(dog, command):
    print()
    print()
    print("======================================")
    print("COMMAND:", command)
    print("======================================")
    
    # MOVEMENT DISABLED MODE
    
    if not ENABLE_MOVEMENT:
        print(
            "Movement is disabled."
        )
        return
  
    # STOP
  
    if command == "STOP":
        print(
            "Stopping PiDog"
        )
        dog.body_stop()
    
    # FORWARD
    # speed = 80
    # step_count = 2
   
    elif command == "FORWARD":
        print(
            "Moving forward"
        )
        dog.do_action(
            "forward",
            step_count=MOVEMENT_STEPS,
            speed=MOVEMENT_SPEED
        )
        dog.wait_all_done()

    # LEFT
    # speed = 80
    # step_count = 2

    elif command == "LEFT":
        print(
            "Turning left"
        )
        dog.do_action(
            "turn_left",
            step_count=MOVEMENT_STEPS,
            speed=MOVEMENT_SPEED
        )
        dog.wait_all_done()
   
    # RIGHT
    # speed = 80
    # step_count = 2
  
    elif command == "RIGHT":
        print(
            "Turning right"
        )
        dog.do_action(
            "turn_right",
            step_count=MOVEMENT_STEPS,
            speed=MOVEMENT_SPEED
        )
        dog.wait_all_done()

    # SIT
  
    elif command == "SIT":
        print(
            "Sitting down"
        )
        dog.do_action(
            "sit",
            speed=60
        )
        dog.wait_all_done()

    # LAY DOWN
   
    elif command == "LAYDOWN":
        print(
            "Lying down"
        )
        dog.do_action(
            "lie",
            speed=60
        )
        dog.wait_all_done()
 
    # PUSH UPS
   
    elif command == "PUSHUPS":
        print(
            "Doing push-ups"
        )
        dog.do_action(
            "push_up",
            step_count=3,
            speed=60
        )
        dog.wait_all_done()

    # TAIL WAG
 
    elif command == "TAILWAG":
        print(
            "Wagging tail"
        )
        dog.do_action(
            "wag_tail",
            step_count=4,
            speed=80
        )
        dog.wait_all_done()

    # GROWL

    elif command == "GROWL":
        print(
            "GROWL gesture detected"
        )
        # Sound can be added later.

# GLOBAL OBJECTS

camera = None
detector = None
dog = None

# START PROGRAM

try:
   
    # START CAMERA
    
    print()
    print(
        "Starting PiDog camera..."
    )
    camera = Picamera2()
    camera_config = (
        camera.create_video_configuration(
            main={
                "size": (640, 480),
                "format": "RGB888"
            }
        )
    )
    camera.configure(
        camera_config
    )
    camera.start()
    time.sleep(1)
    print(
        "Camera ready."
    )
    
    # START MEDIAPIPE

    print(
        "Starting MediaPipe..."
    )
    options = (
        mp.tasks.vision.HandLandmarkerOptions(
            base_options=
                mp.tasks.BaseOptions(
                    model_asset_path=
                        MODEL_PATH
                ),
            running_mode=
                mp.tasks.vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=
                DETECTION_CONFIDENCE,
            min_hand_presence_confidence=
                PRESENCE_CONFIDENCE,
            min_tracking_confidence=
                TRACKING_CONFIDENCE
        )
    )
    detector = (
        mp.tasks.vision.HandLandmarker
        .create_from_options(
            options
        )
    )
    print(
        "MediaPipe ready."
    )
    
    # INITIALIZE PIDOG
 
    print(
        "Initializing PiDog..."
    )
    dog = Pidog()
    time.sleep(1)
    print(
        "PiDog ready."
    )
   
    # DISPLAY CONTROLS
  
    print()
    print(
        "=========================================="
    )
    print(
        "             PIDOG FINAL"
    )
    print(
        "=========================================="
    )
    print()
    print(
        "HAND SIGNAL       PIDOG ACTION"
    )
    print(
        "------------------------------------------"
    )
    print(
        "Index UP       -> FORWARD"
    )
    print(
        "Index LEFT     -> TURN LEFT"
    )
    print(
        "Index RIGHT    -> TURN RIGHT"
    )
    print(
        "Index DOWN     -> LAY DOWN"
    )
    print(
        "Fist           -> STOP"
    )
    print(
        "Two fingers    -> PUSH UPS"
    )
    print(
        "Open hand      -> SIT"
    )
    print(
        "Thumbs up      -> TAIL WAG"
    )
    print(
        "Thumbs down    -> GROWL"
    )
    print(
        "------------------------------------------"
    )
    print()
    print(
        "Movement enabled:",
        ENABLE_MOVEMENT
    )
    print(
        "Movement speed:",
        MOVEMENT_SPEED
    )
    print(
        "Movement steps:",
        MOVEMENT_STEPS
    )
    print(
        "Stable frames:",
        REQUIRED_FRAMES
    )
    print(
        "Cooldown:",
        COMMAND_COOLDOWN,
        "seconds"
    )
    print()
    print(
        "Press Ctrl+C to stop."
    )
    print()
    
    # GESTURE STATE
    candidate_gesture = (
        "UNKNOWN"
    )
    stable_frames = 0
    last_command = None
    last_command_time = 0

    # MAIN LOOP

    while True:
        
        # Capture frame
       
        frame = (
            camera.capture_array()
        )
      
        # Convert to MediaPipe image
        
        mp_image = mp.Image(
            image_format=
                mp.ImageFormat.SRGB,
            data=frame
        )
       
        # VIDEO timestamp
 
        timestamp_ms = (
            time.monotonic_ns()
            // 1_000_000
        )
      
        # MediaPipe detection
       
        result = (
            detector.detect_for_video(
                mp_image,
                timestamp_ms
            )
        )

        # Recognize the gesture

        if result.hand_landmarks:
            hand = (
                result.hand_landmarks[0]
            )
            gesture = (
                recognize_gesture(
                    hand
                )
            )
        else:
            gesture = (
                "NO_HAND"
            )
      
        # Gesture stability
       
        if (
            gesture ==
            candidate_gesture
        ):
            stable_frames += 1
        else:
            candidate_gesture = (
                gesture
            )
            stable_frames = 1
       
        # Display recognition
       
        print(
            f"\rDetected: "
            f"{gesture:<10} "
            f"| Stable: "
            f"{stable_frames:<3}",
            end="",
            flush=True
        )
        
        # Check if command is confirmed
        
        if (
            stable_frames
            >= REQUIRED_FRAMES
        ):
            now = (
                time.monotonic()
            )
            cooldown_done = (
                now -
                last_command_time
                >=
                COMMAND_COOLDOWN
            )
            valid_command = (
                gesture
                != "UNKNOWN"
                and
                gesture
                != "NO_HAND"
            )
            new_command = (
                gesture
                != last_command
            )
            if (
                valid_command
                and cooldown_done
                and new_command
            ):
                execute_command(
                    dog,
                    gesture
                )
                last_command = (
                    gesture
                )
                last_command_time = (
                    now
                )
                stable_frames = 0
       
        # Removing hand resets the command
        
        if gesture == "NO_HAND":
            last_command = None
        # Small delay
        time.sleep(0.01)

# CTRL+C

except KeyboardInterrupt:
    print()
    print()
    print(
        "Ctrl+C detected."
    )
    print(
        "Stopping PiDog Final..."
    )

# ERROR HANDLING

except Exception as error:
    print()
    print()
    print(
        "ERROR:"
    )
    print(
        error
    )

# CLEANUP

finally:
    print()
    print(
        "Cleaning up..."
    )
    # Close MediaPipe
    if detector is not None:
        try:
            detector.close()
        except Exception:
            pass
    # Close camera
    if camera is not None:
        try:
            camera.stop()
            camera.close()
        except Exception:
            pass
    # Stop PiDog
    if dog is not None:
        try:
            dog.body_stop()
            dog.close()
        except Exception:
            pass
    print(
        "PiDog Final closed."
    )

