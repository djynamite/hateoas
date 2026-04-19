class NoContentTypeError(Exception):
    TEMPLATE = "{class_name} must define {expected_attribute} or {expected_callable}"
