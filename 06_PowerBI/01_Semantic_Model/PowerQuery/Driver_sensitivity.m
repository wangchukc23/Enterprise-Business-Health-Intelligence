let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_driver_sensitivity.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"PairID", type text}, {"Scenario", type text}, {"N", Int64.Type}, {"Pearson", type number}, {"Spearman", type number}}, "en-US")
in
    Typed
