let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_anomaly_method_counts.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"Method", type text}, {"MethodFlags", Int64.Type}}, "en-US")
in
    Typed
