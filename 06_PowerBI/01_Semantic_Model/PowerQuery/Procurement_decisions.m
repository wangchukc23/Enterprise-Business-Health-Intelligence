let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_procurement_decisions.csv"), [Delimiter=",", Columns=16, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Policy", type text}, {"N", Int64.Type}, {"TN", Int64.Type}, {"FP", Int64.Type}, {"FN", Int64.Type}, {"TP", Int64.Type}, {"Alerts", Int64.Type}, {"NoAlerts", Int64.Type}, {"ActualLate", Int64.Type}, {"ActualOnTime", Int64.Type}, {"AlertRate", type number}, {"RetrospectiveLateCapture", type number}, {"MissRate", type number}, {"FalseAlertShare", type number}, {"AlertPrecision", type number}}, "en-US")
in
    Typed
