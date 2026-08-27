from inference import get_model

model = get_model(
    model_id="indian-currency-detection-elfyf/1",
    api_key="xJIe3GUzij1f8rb3U0Em"
)

result = model.infer("test_image.jpg")

print(result)