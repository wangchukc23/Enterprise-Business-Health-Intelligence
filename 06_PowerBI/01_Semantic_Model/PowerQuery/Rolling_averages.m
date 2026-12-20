let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_rolling_averages.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Period", type text}, {"Measure", type text}, {"Rolling3", type number}}, "en-US")
in
    Typed
