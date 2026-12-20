"""Write a small valid PDF with a two-item outline, for verification uploads.

Usage: python3 make_sample_pdf.py OUT.pdf
"""
import sys

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def add_text_page(writer, lines):
    page = writer.add_blank_page(width=612, height=792)
    content = "BT /F1 18 Tf 72 720 Td 16 TL\n" + "".join(
        "(%s) Tj T*\n" % line.replace("(", "\\(").replace(")", "\\)")
        for line in lines
    ) + "ET"
    stream = DecodedStreamObject()
    stream.set_data(content.encode("latin-1"))
    page[NameObject("/Contents")] = stream
    res = page.get("/Resources")
    if res is None:
        res = DictionaryObject()
        page[NameObject("/Resources")] = res
    res[NameObject("/Font")] = DictionaryObject({
        NameObject("/F1"): DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })
    })
    return page


def main():
    out = sys.argv[1]
    writer = PdfWriter()
    add_text_page(writer, ["First Chapter", "The first chapter body text."])
    writer.add_outline_item("First Chapter", 0)
    add_text_page(writer, ["Second Chapter", "The second chapter body text."])
    writer.add_outline_item("Second Chapter", 1)
    with open(out, "wb") as f:
        writer.write(f)
    print("wrote", out)


if __name__ == "__main__":
    main()
