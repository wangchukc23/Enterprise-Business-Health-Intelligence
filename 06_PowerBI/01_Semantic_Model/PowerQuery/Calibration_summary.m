let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_calibration_summary.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Policy", type text}, {"ECE", type number}, {"Brier", type number}, {"MeanProbability", type number}, {"ObservedRate", type number}, {"OperationalApproval", type logical}}, "en-US")
in
    Typed
