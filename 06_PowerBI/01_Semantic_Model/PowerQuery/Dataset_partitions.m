let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_dataset_partitions.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Partition", type text}, {"Rows", Int64.Type}, {"First", type date}, {"Last", type date}}, "en-US")
in
    Typed
