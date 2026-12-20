let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_robust_baselines.csv"), [Delimiter=",", Columns=10, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"N", Int64.Type}, {"Status", type text}, {"Median", type number}, {"IQR", type number}, {"MAD", type number}, {"Lower", type number}, {"Upper", type number}, {"P99", type number}}, "en-US")
in
    Typed
