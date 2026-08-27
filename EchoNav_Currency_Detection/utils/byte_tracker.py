import supervision as sv


class CurrencyByteTracker:

    def __init__(self):

        self.tracker = sv.ByteTrack()

        self.seen_ids = {}


    def update(
        self,
        detections
    ):

        tracked = self.tracker.update_with_detections(
            detections
        )

        return tracked