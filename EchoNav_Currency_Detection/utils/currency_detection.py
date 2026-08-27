import cv2

from config import (
    CAMERA_INDEX,
    CONFIDENCE_THRESHOLD
)

from utils.roboflow_detector import detect_currency
from utils.currency_processor import get_currency_value
from utils.tts import TextToSpeech



# =====================================
# CHECK NOTE MODE
# =====================================

def check_note_mode():

    print("Currency mode: CHECK NOTE")


    camera = cv2.VideoCapture(
        CAMERA_INDEX
    )


    tts = TextToSpeech()


    last_value = None
    candidate_value = None
    stable_count = 0
    no_detection_count = 0


    REQUIRED_FRAMES = 5
    RESET_FRAMES = 20



    while True:


        ret, frame = camera.read()

        if not ret:
            break



        result = detect_currency(frame)



        predictions = result.get(
            "predictions",
            []
        )



        if len(predictions) == 0:


            no_detection_count += 1


            if no_detection_count >= RESET_FRAMES:

                last_value = None
                candidate_value = None
                stable_count = 0


            continue


        else:

            no_detection_count = 0




        for p in predictions:



            if p["confidence"] < CONFIDENCE_THRESHOLD:

                continue



            value = get_currency_value(
                p["class"]
            )


            if value is None:

                continue




            if value == candidate_value:

                stable_count += 1

            else:

                candidate_value = value
                stable_count = 1




            if (
                stable_count >= REQUIRED_FRAMES
                and value != last_value
            ):


                print(
                    "Detected:",
                    p["class"],
                    "Confidence:",
                    round(p["confidence"],2)
                )


                tts.speak(
                    f"{value} rupee note"
                )


                last_value = value




            x = int(p["x"])
            y = int(p["y"])

            w = int(p["width"])
            h = int(p["height"])



            x1 = int(x-w/2)
            y1 = int(y-h/2)

            x2 = int(x+w/2)
            y2 = int(y+h/2)



            cv2.rectangle(
                frame,
                (x1,y1),
                (x2,y2),
                (0,255,0),
                2
            )



            cv2.putText(
                frame,
                f"{value} Rupees",
                (x1,y1-10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0,255,0),
                2
            )



        cv2.imshow(
            "Check Note",
            frame
        )


        if cv2.waitKey(1)==ord("q"):

            break



    camera.release()

    cv2.destroyAllWindows()





# =====================================
# COUNT MONEY MODE
# ONE BY ONE AUTOMATIC COUNTING
# =====================================

def count_money_mode():

    print("Currency mode: COUNT MONEY")


    camera = cv2.VideoCapture(
        CAMERA_INDEX
    )


    tts = TextToSpeech()



    # New session starts from zero

    total = 0



    candidate_value = None

    stable_count = 0

    note_added = False

    no_detection_count = 0



    REQUIRED_FRAMES = 5

    RESET_FRAMES = 20




    while True:



        ret, frame = camera.read()


        if not ret:

            break




        result = detect_currency(frame)



        predictions = result.get(
            "predictions",
            []
        )



        detected_value = None




        for p in predictions:



            if p["confidence"] < CONFIDENCE_THRESHOLD:

                continue



            value = get_currency_value(
                p["class"]
            )



            if value is None:

                continue



            detected_value = value



            x = int(p["x"])
            y = int(p["y"])

            w = int(p["width"])
            h = int(p["height"])



            x1 = int(x-w/2)
            y1 = int(y-h/2)

            x2 = int(x+w/2)
            y2 = int(y+h/2)



            cv2.rectangle(
                frame,
                (x1,y1),
                (x2,y2),
                (0,255,0),
                2
            )



            cv2.putText(
                frame,
                f"{value} Rupees",
                (x1,y1-10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0,255,0),
                2
            )


            break





        # -----------------------------
        # Stable note detection
        # -----------------------------

        if detected_value is not None:



            no_detection_count = 0



            if detected_value == candidate_value:

                stable_count += 1


            else:

                candidate_value = detected_value

                stable_count = 1




            if (
                stable_count >= REQUIRED_FRAMES
                and note_added == False
            ):



                total += detected_value


                note_added = True



                print(
                    "Added:",
                    detected_value,
                    "Total:",
                    total
                )



                tts.speak(
                    f"{detected_value} rupees added. Total is {total} rupees"
                )



        else:



            no_detection_count += 1



            if no_detection_count >= RESET_FRAMES:



                note_added = False

                candidate_value = None

                stable_count = 0





        cv2.putText(
            frame,
            f"TOTAL: {total} Rupees",
            (30,50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0,255,0),
            2
        )



        cv2.imshow(
            "Count Money",
            frame
        )



        if cv2.waitKey(1)==ord("q"):

            break





    camera.release()

    cv2.destroyAllWindows()