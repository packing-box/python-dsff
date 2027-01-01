# -*- coding: UTF-8 -*-
from .__common__ import *


__all__ = ["from_csv", "is_csv", "load_csv", "to_csv"]


def from_csv(dsff, path=None, exclude=DEFAULT_EXCL, **kw):
    """ Populate the DSFF file from a CSV file. """
    dsff.write(**load_csv(path, exclude))


@text_or_path
def is_csv(text, **kw):
    """ Check if the input text or path is a valid CSV. """
    try:
        # binary data (control characters other than whitespaces) is not a CSV
        if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text := ensure_str(text)):
            return False
        dialect = csvmod.Sniffer().sniff(text)
        csvmod.Sniffer().has_header(text)
        return True
    except (csvmod.Error, UnicodeDecodeError):
        return False


def load_csv(path, exclude=DEFAULT_EXCL, **kw):
    """ Load a CSV file as a dictionary with data, features and metadata. """
    data = {'metadata': {}}
    with open(expanduser(path), newline='', encoding="utf-8") as f:
        # a blank line yields an empty list
        data['data'] = [r for r in csvmod.reader(f, delimiter=CSV_DELIMITER) if len(r) > 0]
    if len(data['data']) == 0:
        raise BadInputData("The CSV file is empty")
    data['features'] = {h: "" for h in data['data'][0] if h not in exclude and h != TARGET_NAME}
    return data


def to_csv(dsff, path=None, text=False, **kw):
    """ Create a CSV from the data worksheet, saved as a file or output as a string. """
    with (StringIO() if text else open(path, 'w+', newline='', encoding="utf-8")) as f:
        writer = csvmod.writer(f, delimiter=";")
        for row in dsff.data:
            writer.writerow(row)
        if text:
            return f.getvalue()

