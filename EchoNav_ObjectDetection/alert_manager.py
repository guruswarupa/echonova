import time

from config import OBJECT_PRIORITIES


class AlertManager:

    def __init__(self, cooldown=4, required_frames=2):

        self.cooldown = cooldown
        self.required_frames = required_frames

        # ========================================
        # ALERT STATE
        # ========================================

        # Last scene that was announced
        self.last_announced_state = None

        # Current candidate scene
        self.pending_state = None
        self.pending_count = 0

        # Time of last announcement
        self.last_alert_time = 0

    # ========================================
    # CREATE DETECTION STATE
    # ========================================

    def create_state(self, detections):

        if not detections:
            return tuple()

        # ========================================
        # GROUP OBJECTS
        # ========================================

        grouped = {}

        for detection in detections:

            object_name = detection["object"]
            position = detection["position"]
            proximity = detection["proximity"]

            key = (
                object_name,
                position,
                proximity
            )

            if key not in grouped:
                grouped[key] = 0

            grouped[key] += 1

        # ========================================
        # CREATE STABLE STATE
        # ========================================

        state = []

        for (
            object_name,
            position,
            proximity
        ), count in grouped.items():

            state.append(
                (
                    object_name,
                    count,
                    position,
                    proximity
                )
            )

        # Sort so detection order doesn't matter
        state.sort()

        return tuple(state)

    # ========================================
    # CHECK WHETHER ALERT IS REQUIRED
    # ========================================

    def should_alert(self, detections):

        current_time = time.time()

        current_state = self.create_state(
            detections
        )

        # ========================================
        # NOTHING DETECTED
        # ========================================

        if not current_state:
            return False

        # ========================================
        # FIRST DETECTION
        # ========================================

        if self.last_announced_state is None:

            self.last_announced_state = current_state
            self.last_alert_time = current_time

            return True

        # ========================================
        # SAME AS LAST ANNOUNCED
        # ========================================

        if current_state == self.last_announced_state:

            self.pending_state = None
            self.pending_count = 0

            return False

        # ========================================
        # NEW STATE
        # ========================================

        if current_state != self.pending_state:

            # First time seeing this new state
            self.pending_state = current_state
            self.pending_count = 1

            return False

        else:

            # Same new state detected again
            self.pending_count += 1

        # ========================================
        # WAIT FOR STABILITY
        # ========================================

        if self.pending_count < self.required_frames:
            return False

        # ========================================
        # COOLDOWN
        # ========================================

        if (
            current_time - self.last_alert_time
            < self.cooldown
        ):
            return False

        # ========================================
        # ACCEPT NEW STATE
        # ========================================

        self.last_announced_state = current_state
        self.last_alert_time = current_time

        self.pending_state = None
        self.pending_count = 0

        return True

    # ========================================
    # CALCULATE ALERT PRIORITY
    # ========================================

    def calculate_priority(self, detections):

        if not detections:
            return 0

        highest_priority = 0

        for detection in detections:

            object_name = detection["object"]
            proximity = detection["proximity"]
            movement = detection["movement"]

            # ========================================
            # BASE PRIORITY BY OBJECT
            # ========================================

            priority = OBJECT_PRIORITIES.get(
                object_name,
                30
            )

            # ========================================
            # PROXIMITY
            # ========================================

            if proximity == "very close":

                priority += 50

            elif proximity == "nearby":

                priority += 20

            elif proximity == "far":

                priority += 0

            # ========================================
            # MOVEMENT
            # ========================================

            if movement == "approaching":

                priority += 40

            elif movement == "moving left":

                priority += 10

            elif movement == "moving right":

                priority += 10

            elif movement == "moving away":

                priority -= 10

            # ========================================
            # KEEP PRIORITY VALID
            # ========================================

            priority = max(
                priority,
                0
            )

            # ========================================
            # GET HIGHEST PRIORITY
            # ========================================

            highest_priority = max(
                highest_priority,
                priority
            )

        return highest_priority