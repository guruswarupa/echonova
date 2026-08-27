import cv2
from inference import get_model


API_KEY = "YOUR_ROBOFLOW_API_KEY"

model = get_model(
    model_id="indian-currency-detection-elfyf/1",
    api_key="xJIe3GUzij1f8rb3U0Em"
)


cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()

    if not ret:
        break

    # Run detection
    result = model.infer(frame)

    predictions = result[0].predictions

    for pred in predictions:
        x = int(pred.x)
        y = int(pred.y)
        w = int(pred.width)
        h = int(pred.height)

        confidence = pred.confidence
        currency = pred.class_name

        # Bounding box
        x1 = int(x - w / 2)
        y1 = int(y - h / 2)
        x2 = int(x + w / 2)
        y2 = int(y + h / 2)

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0,255,0),
            2
        )

        cv2.putText(
            frame,
            f"{currency} Rs {confidence:.2f}",
            (x1, y1-10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0,255,0),
            2
        )

        print(
            currency,
            "confidence:",
            round(confidence,3)
        )


    cv2.imshow(
        "Currency Detection",
        frame
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


cap.release()
cv2.destroyAllWindows()