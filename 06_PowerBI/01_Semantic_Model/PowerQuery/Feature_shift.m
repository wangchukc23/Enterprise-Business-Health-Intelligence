let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_feature_shift.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Feature", type text}, {"Partition", type text}, {"TrainN", Int64.Type}, {"ComparisonN", Int64.Type}, {"TrainMean", type number}, {"ComparisonMean", type number}, {"StandardizedMeanShift", type number}}, "en-US")
in
    Typed
