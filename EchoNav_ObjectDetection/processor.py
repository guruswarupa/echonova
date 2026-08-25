from collections import Counter
import math


class DetectionProcessor:

    def __init__(self):

        # Store previous position/size of tracked objects
        self.previous_objects = {}

        # How much change is required before
        # we consider an object to be moving left/right
        self.movement_threshold = 15

        # Number of frames used to confirm
        # approaching / moving away
        self.movement_history_size = 5

        # Minimum overall area change required
        # before we call something approaching/away
        self.area_change_threshold = 0.08

    # ========================================
    # PROCESS YOLO DETECTIONS
    # ========================================

    def process(self, result):

        frame_height, frame_width = result.orig_shape

        detections = []

        if result.boxes is None:
            return detections

        for box in result.boxes:

            confidence = float(box.conf[0])

            class_id = int(box.cls[0])

            object_name = result.names[class_id]

            x1, y1, x2, y2 = box.xyxy[0].tolist()

            # ========================================
            # TRACK ID
            # ========================================

            if box.id is not None:

                track_id = int(box.id[0])

            else:

                track_id = None

            # ========================================
            # CENTER
            # ========================================

            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2

            # ========================================
            # BOUNDING BOX SIZE
            # ========================================

            box_width = x2 - x1
            box_height = y2 - y1

            box_area = box_width * box_height

            image_area = frame_width * frame_height

            area_ratio = box_area / image_area

            # ========================================
            # MOVEMENT
            # ========================================

            movement = "stationary"

            if track_id is not None:

                previous = self.previous_objects.get(
                    track_id
                )

                # ========================================
                # FIRST TIME SEEING OBJECT
                # ========================================

                if previous is None:

                    self.previous_objects[track_id] = {

                        "center_x": center_x,

                        "center_y": center_y,

                        "area_ratio": area_ratio,

                        "area_history": [area_ratio]
                    }

                else:

                    previous_x = previous["center_x"]

                    previous_y = previous["center_y"]

                    previous_area = previous["area_ratio"]

                    area_history = previous.get(
                        "area_history",
                        []
                    )

                    # ========================================
                    # ADD CURRENT AREA TO HISTORY
                    # ========================================

                    area_history.append(area_ratio)

                    # Keep only recent frames
                    if len(area_history) > self.movement_history_size:

                        area_history.pop(0)

                    # ========================================
                    # CALCULATE POSITION MOVEMENT
                    # ========================================

                    distance = math.sqrt(

                        (center_x - previous_x) ** 2
                        +
                        (center_y - previous_y) ** 2

                    )

                    # ========================================
                    # HORIZONTAL MOVEMENT
                    # ========================================

                    if distance > self.movement_threshold:

                        if center_x > previous_x:

                            movement = "moving right"

                        elif center_x < previous_x:

                            movement = "moving left"

                    # ========================================
                    # APPROACHING / MOVING AWAY
                    # ========================================

                    else:

                        # Need enough history
                        # before deciding approaching/away

                        if len(area_history) >= 3:

                            first_area = area_history[0]

                            latest_area = area_history[-1]

                            # Avoid division by zero
                            if first_area > 0:

                                area_change = (
                                    latest_area - first_area
                                ) / first_area

                                # --------------------------------
                                # APPROACHING
                                # --------------------------------

                                if (
                                    area_change
                                    >= self.area_change_threshold
                                ):

                                    # Make sure growth is
                                    # generally consistent

                                    increasing = True

                                    for i in range(
                                        1,
                                        len(area_history)
                                    ):

                                        if (
                                            area_history[i]
                                            <
                                            area_history[i - 1]
                                            * 0.97
                                        ):

                                            increasing = False

                                            break

                                    if increasing:

                                        movement = "approaching"

                                # --------------------------------
                                # MOVING AWAY
                                # --------------------------------

                                elif (
                                    area_change
                                    <= -self.area_change_threshold
                                ):

                                    decreasing = True

                                    for i in range(
                                        1,
                                        len(area_history)
                                    ):

                                        if (
                                            area_history[i]
                                            >
                                            area_history[i - 1]
                                            * 1.03
                                        ):

                                            decreasing = False

                                            break

                                    if decreasing:

                                        movement = "moving away"

                    # ========================================
                    # SAVE CURRENT OBJECT INFORMATION
                    # ========================================

                    self.previous_objects[track_id] = {

                        "center_x": center_x,

                        "center_y": center_y,

                        "area_ratio": area_ratio,

                        "area_history": area_history
                    }

            # ========================================
            # POSITION
            # ========================================

            if center_x < frame_width / 3:

                position = "left"

            elif center_x < (2 * frame_width / 3):

                position = "center"

            else:

                position = "right"

            # ========================================
            # PROXIMITY
            # ========================================

            if area_ratio >= 0.30:

                proximity = "very close"

            elif area_ratio >= 0.12:

                proximity = "nearby"

            elif area_ratio >= 0.04:

                proximity = "far"

            else:

                proximity = "very far"

            # ========================================
            # CREATE DETECTION
            # ========================================

            detection = {

                "object": object_name,

                "track_id": track_id,

                "confidence": confidence,

                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,

                "center_x": center_x,
                "center_y": center_y,

                "position": position,

                "proximity": proximity,

                "movement": movement,

                "area_ratio": area_ratio
            }

            detections.append(detection)

        return detections

    # ========================================
    # COUNT OBJECTS
    # ========================================

    def count_objects(self, detections):

        counts = Counter()

        seen_ids = set()

        for detection in detections:

            object_name = detection["object"]

            track_id = detection["track_id"]

            # ========================================
            # TRACKING AVAILABLE
            # ========================================

            if track_id is not None:

                unique_key = (
                    object_name,
                    track_id
                )

                if unique_key in seen_ids:

                    continue

                seen_ids.add(unique_key)

            counts[object_name] += 1

        return counts

    # ========================================
    # GROUP OBJECTS BY POSITION
    # ========================================

    def group_by_position(self, detections):

        grouped = {

            "left": [],
            "center": [],
            "right": []
        }

        for detection in detections:

            position = detection["position"]

            grouped[position].append(
                detection
            )

        return grouped

    # ========================================
    # FILTER IMPORTANT OBJECTS
    # ========================================

    def filter_for_announcement(self, detections):

        if not detections:

            return []

        filtered = []

        # ========================================
        # IMPORTANT OBJECTS
        # ========================================

        important_objects = {

            "person",
            "car",
            "truck",
            "bus",
            "motorcycle",
            "bicycle",
            "dog",
            "cat",
            "chair",
            "couch",
            "bench",
            "suitcase"
        }

        # ========================================
        # FILTER DETECTIONS
        # ========================================

        for detection in detections:

            object_name = detection["object"]

            proximity = detection["proximity"]

            # --------------------------------
            # ALWAYS ANNOUNCE VERY CLOSE
            # --------------------------------

            if proximity == "very close":

                filtered.append(detection)

                continue

            # --------------------------------
            # ANNOUNCE IMPORTANT OBJECTS
            # --------------------------------

            if object_name in important_objects:

                # Don't announce very far objects

                if proximity != "very far":

                    filtered.append(detection)

        return filtered

    # ========================================
    # CREATE VOICE SENTENCE
    # ========================================

    def create_sentence(self, detections):

        if not detections:

            return ""

        # ========================================
        # REMOVE DUPLICATE TRACKED OBJECTS
        # ========================================

        unique_detections = []

        seen_ids = set()

        for detection in detections:

            object_name = detection["object"]

            track_id = detection["track_id"]

            # --------------------------------
            # TRACKING ID AVAILABLE
            # --------------------------------

            if track_id is not None:

                unique_key = (
                    object_name,
                    track_id
                )

                if unique_key in seen_ids:

                    continue

                seen_ids.add(unique_key)

            unique_detections.append(
                detection
            )

        # ========================================
        # GROUP BY POSITION
        # ========================================

        position_groups = {

            "left": [],
            "center": [],
            "right": []
        }

        for detection in unique_detections:

            position = detection["position"]

            position_groups[position].append(
                detection
            )

        # ========================================
        # POSITION TEXT
        # ========================================

        position_text = {

            "left": "on your left",

            "center": "ahead",

            "right": "on your right"
        }

        sentences = []

        # ========================================
        # PROCESS EACH POSITION
        # ========================================

        for position in [

            "left",
            "center",
            "right"

        ]:

            objects = position_groups[position]

            if not objects:

                continue

            # ========================================
            # GROUP BY OBJECT + PROXIMITY + MOVEMENT
            # ========================================

            grouped = {}

            for detection in objects:

                object_name = detection["object"]

                proximity = detection["proximity"]

                movement = detection["movement"]

                key = (
                    object_name,
                    proximity,
                    movement
                )

                if key not in grouped:

                    grouped[key] = 0

                grouped[key] += 1

            object_parts = []

            # ========================================
            # CREATE OBJECT TEXT
            # ========================================

            for (
                name,
                proximity,
                movement
            ), count in grouped.items():

                # --------------------------------
                # PERSON
                # --------------------------------

                if name == "person":

                    if count == 1:

                        object_text = "1 person"

                    else:

                        object_text = f"{count} people"

                # --------------------------------
                # OTHER OBJECTS
                # --------------------------------

                else:

                    if count == 1:

                        object_text = f"1 {name}"

                    else:

                        object_text = f"{count} {name}s"

                # --------------------------------
                # PROXIMITY
                # --------------------------------

                proximity_text = {

                    "very close": "very close",

                    "nearby": "nearby",

                    "far": "far",

                    "very far": "very far"

                }.get(

                    proximity,

                    ""
                )

                # --------------------------------
                # MOVEMENT TEXT
                # --------------------------------

                movement_text = ""

                if movement != "stationary":

                    movement_text = f", {movement}"

                # --------------------------------
                # COMBINE OBJECT + PROXIMITY
                # --------------------------------

                if proximity_text:

                    object_parts.append(

                        f"{object_text} "
                        f"{proximity_text}"
                        f"{movement_text}"

                    )

                else:

                    object_parts.append(

                        object_text

                    )

            # ========================================
            # CREATE POSITION SENTENCE
            # ========================================

            object_text = ", ".join(
                object_parts
            )

            sentence = (

                f"{object_text} "
                f"{position_text[position]}"

            )

            sentences.append(
                sentence
            )

        # ========================================
        # FINAL SENTENCE
        # ========================================

        return ", ".join(
            sentences
        )