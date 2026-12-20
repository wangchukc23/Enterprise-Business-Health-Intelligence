let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_seasonality.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"Month", Int64.Type}, {"N", Int64.Type}, {"MeanDetrended", type number}}, "en-US")
in
    Typed
