# 515K Hotel Reviews Data in Europe

**Sources (official docs, retrieved Dec 2026):**
- https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe
- https://www.kaggle.com/datasets/jiashenliu/515k-hotel-reviews-data-in-europe
- docs/04-dataset.md

- ~515,000 Booking.com reviews of ~1,490 luxury hotels in Europe (Amsterdam, Barcelona, London, Milan, Paris, Vienna).
- Key columns: `Hotel_Address`, `Hotel_Name`, `Reviewer_Nationality`, `Negative_Review`, `Positive_Review`, `Review_Total_Negative_Word_Counts`, `Review_Total_Positive_Word_Counts`, `Reviewer_Score`, `Average_Score`, `Tags`, `Review_Date`, `lat`, `lng`.
- Each review has separate positive and negative text fields. Placeholders `"No Negative"` / `"No Positive"` mean the field is empty. Drop them.
- City: last words of `Hotel_Address` ("... 08019 Barcelona Spain", "... Milan Italy", "... Paris France"). Watch "London United Kingdom" (3 tokens).
- Text is English, natural, lightly cleaned (leading/trailing spaces). Good for collocations, VADER and NER.
- Project sample: ~3,000 reviews per city × {Barcelona, Milan, Paris}, fixed seed, both fields kept as separate documents with a `polarity` label.
- Verify file names and format on the HF repo (Parquet or CSV) before coding, and pin a `revision`.
