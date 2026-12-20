let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_calibration_bins.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Policy", type text}, {"Bin", Int64.Type}, {"N", Int64.Type}, {"MeanProbability", type number}, {"ObservedRate", type number}}, "en-US")
in
    Typed
