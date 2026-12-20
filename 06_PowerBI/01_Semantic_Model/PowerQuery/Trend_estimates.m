let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_trend_estimates.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"N", Int64.Type}, {"SlopePerMonth", type number}, {"Certified", type logical}}, "en-US")
in
    Typed
