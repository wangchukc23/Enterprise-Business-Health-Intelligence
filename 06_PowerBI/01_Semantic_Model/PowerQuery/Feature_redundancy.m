let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_feature_redundancy.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"First", type text}, {"Second", type text}, {"Spearman", type number}}, "en-US")
in
    Typed
