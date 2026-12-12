

API_KEY = "xJIe3GUzij1f8rb3U0Em"  # Replace with your actual Roboflow API key


model = None


def detect_currency(frame):

    global model
    if model is None:
        from inference import get_model
        model = get_model(
            model_id="indian-currency-detection-elfyf/1",
            api_key=API_KEY
        )
    result = model.infer(frame)


    predictions = []


    for p in result[0].predictions:

        predictions.append({

            "x": p.x,
            "y": p.y,

            "width": p.width,
            "height": p.height,

            "confidence": p.confidence,

            "class": p.class_name

        })


    return {
        "predictions": predictions
    }