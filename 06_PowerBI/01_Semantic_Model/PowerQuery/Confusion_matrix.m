let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_confusion_matrix.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Partition", type text}, {"Policy", type text}, {"Cell", type text}, {"Actual", Int64.Type}, {"Predicted", Int64.Type}, {"Count", Int64.Type}, {"CohortN", Int64.Type}}, "en-US")
in
    Typed
