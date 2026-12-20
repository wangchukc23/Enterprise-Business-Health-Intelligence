let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_model_metrics.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Partition", type text}, {"Policy", type text}, {"Metric", type text}, {"Value", type number}, {"Unit", type text}, {"CohortN", Int64.Type}, {"OperationalApproval", type logical}}, "en-US")
in
    Typed
