NAME = "mirror"
VERSION = "1.0.0"


def apply(image, point, params):
    return {"xy": [2.0 * float(params["axis_x"]) - float(point[0]), float(point[1])]}
