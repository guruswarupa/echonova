
import re
from difflib import SequenceMatcher


class TextProcessor:

    def __init__(self):

        # ========================================
        # PAGE MEMORY
        # ========================================

        self.last_spoken_text = ""

        # Current candidate page
        self.pending_text = ""

        # Number of similar scans required
        self.required_matches = 2

        self.match_count = 0

        # Minimum similarity between OCR scans
        self.similarity_threshold = 0.85

    # ========================================
    # CLEAN OCR TEXT
    # ========================================

    def clean_text(self, detected_text):

        if not detected_text:
            return ""

        if isinstance(detected_text, str):
            detected_text = [detected_text]

        cleaned_parts = []

        for text in detected_text:

            if not text:
                continue

            text = text.strip()

            text = re.sub(
                r"\s+",
                " ",
                text
            )

            # Ignore extremely short OCR noise
            if len(text) <= 1:
                continue

            cleaned_parts.append(text)

        return " ".join(cleaned_parts).strip()

    # ========================================
    # NORMALIZE TEXT
    # ========================================

    def normalize_text(self, text):

        if not text:
            return ""

        text = text.lower()

        # Remove punctuation
        text = re.sub(
            r"[^a-z0-9\s]",
            "",
            text
        )

        # Remove extra spaces
        text = re.sub(
            r"\s+",
            " ",
            text
        )

        return text.strip()

    # ========================================
    # TEXT SIMILARITY
    # ========================================

    def text_similarity(self, text1, text2):

        text1 = self.normalize_text(text1)
        text2 = self.normalize_text(text2)

        if not text1 or not text2:
            return 0.0

        return SequenceMatcher(
            None,
            text1,
            text2
        ).ratio()

    # ========================================
    # GET OCR BOX CENTER
    # ========================================

    def get_box_center(self, bbox):

        x_coordinates = [
            point[0]
            for point in bbox
        ]

        y_coordinates = [
            point[1]
            for point in bbox
        ]

        center_x = (
            min(x_coordinates)
            + max(x_coordinates)
        ) / 2

        center_y = (
            min(y_coordinates)
            + max(y_coordinates)
        ) / 2

        return center_x, center_y

    # ========================================
    # SORT OCR RESULTS
    # ========================================

    def sort_reading_order(self, results):

        if not results:
            return []

        items = []

        for result in results:

            bbox = result[0]

            text = result[1]

            confidence = float(result[2])

            center_x, center_y = (
                self.get_box_center(bbox)
            )

            # Calculate box height
            y_coordinates = [
                point[1]
                for point in bbox
            ]

            height = (
                max(y_coordinates)
                - min(y_coordinates)
            )

            items.append(
                {
                    "bbox": bbox,
                    "text": text,
                    "confidence": confidence,
                    "center_x": center_x,
                    "center_y": center_y,
                    "height": height
                }
            )

        if not items:
            return []

        # ========================================
        # SORT TOP -> BOTTOM
        # ========================================

        items.sort(
            key=lambda item: item["center_y"]
        )

        # ========================================
        # ESTIMATE TEXT HEIGHT
        # ========================================

        heights = [
            item["height"]
            for item in items
            if item["height"] > 0
        ]

        if heights:

            average_height = (
                sum(heights)
                / len(heights)
            )

        else:

            average_height = 20

        # ========================================
        # GROUP INTO LINES
        # ========================================

        lines = []

        for item in items:

            added_to_line = False

            # Dynamic tolerance.
            # Larger text gets a larger tolerance.
            line_tolerance = max(
                average_height * 0.75,
                item["height"] * 0.60,
                12
            )

            for line in lines:

                line_y = line["center_y"]

                if abs(
                    item["center_y"] - line_y
                ) <= line_tolerance:

                    line["items"].append(item)

                    # Recalculate line center
                    line["center_y"] = (
                        sum(
                            x["center_y"]
                            for x in line["items"]
                        )
                        /
                        len(line["items"])
                    )

                    added_to_line = True

                    break

            if not added_to_line:

                lines.append(
                    {
                        "center_y": item["center_y"],
                        "items": [item]
                    }
                )

        # ========================================
        # SORT LINES TOP -> BOTTOM
        # ========================================

        lines.sort(
            key=lambda line: line["center_y"]
        )

        ordered_items = []

        # ========================================
        # SORT EACH LINE LEFT -> RIGHT
        # ========================================

        for line in lines:

            line["items"].sort(
                key=lambda item: item["center_x"]
            )

            ordered_items.extend(
                line["items"]
            )

        return ordered_items

    # ========================================
    # CREATE PAGE TEXT
    # ========================================

    def create_page_text(self, results):

        if not results:
            return ""

        ordered_results = (
            self.sort_reading_order(results)
        )

        text_parts = []

        for item in ordered_results:

            text = self.clean_text(
                item["text"]
            )

            if not text:
                continue

            text_parts.append(text)

        if not text_parts:
            return ""

        # ========================================
        # COMBINE IN READING ORDER
        # ========================================

        page_text = " ".join(
            text_parts
        )

        page_text = re.sub(
            r"\s+",
            " ",
            page_text
        )

        return page_text.strip()

    # ========================================
    # CHECK STABLE NEW PAGE
    # ========================================

    def is_stable_new_text(self, text):

        if not text:
            return False

        normalized_text = (
            self.normalize_text(text)
        )

        if not normalized_text:
            return False

        # ========================================
        # SAME AS LAST SPOKEN
        # ========================================

        if (
            self.text_similarity(
                text,
                self.last_spoken_text
            )
            >= self.similarity_threshold
        ):

            self.pending_text = ""
            self.match_count = 0

            return False

        # ========================================
        # FIRST PAGE/CANDIDATE
        # ========================================

        if not self.pending_text:

            self.pending_text = text

            self.match_count = 1

            return False

        # ========================================
        # COMPARE WITH CURRENT CANDIDATE
        # ========================================

        similarity = self.text_similarity(
            text,
            self.pending_text
        )

        # ========================================
        # SIMILAR OCR RESULT
        # ========================================

        if similarity >= self.similarity_threshold:

            self.match_count += 1

            # Keep the more complete OCR result.
            if len(normalized_text) > len(
                self.normalize_text(
                    self.pending_text
                )
            ):

                self.pending_text = text

        # ========================================
        # DIFFERENT PAGE
        # ========================================

        else:

            self.pending_text = text

            self.match_count = 1

        # ========================================
        # WAIT FOR STABILITY
        # ========================================

        if (
            self.match_count
            < self.required_matches
        ):

            return False

        # ========================================
        # ACCEPT PAGE
        # ========================================

        self.last_spoken_text = (
            self.pending_text
        )

        self.pending_text = ""

        self.match_count = 0

        return True

