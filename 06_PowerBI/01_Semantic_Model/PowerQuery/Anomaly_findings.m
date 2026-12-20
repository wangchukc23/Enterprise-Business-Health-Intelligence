let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_anomaly_findings.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"Population", Int64.Type}, {"UniqueFlagged", Int64.Type}, {"FlagRate", type number}, {"MethodCounts", type text}, {"TemporalFlags", Int64.Type}, {"Certified", type logical}, {"Recommendation", type text}}, "en-US")
in
    Typed
