let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_period_comparisons.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Frequency", type text}, {"Period", type text}, {"Measure", type text}, {"Lag", Int64.Type}, {"Change", type number}, {"PercentChange", type number}, {"PercentagePointChange", type number}}, "en-US")
in
    Typed
