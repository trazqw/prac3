from xml.etree import ElementTree as et


def fill_element(element, value):
    if isinstance(value, dict):
        for name, child in value.items():
            fill_element(et.SubElement(element, name), child)
    else:
        element.text = str(value)


def to_xml(value):
    root = et.Element("config")
    fill_element(root, value)
    et.indent(root, space="    ")
    return et.tostring(root, encoding="unicode", xml_declaration=True)
