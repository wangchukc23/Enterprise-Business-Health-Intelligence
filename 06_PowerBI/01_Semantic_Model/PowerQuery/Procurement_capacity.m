let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_procurement_capacity.csv"), [Delimiter=",", Columns=10, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Policy", type text}, {"N", Int64.Type}, {"HypotheticalCapacityShare", type number}, {"HypotheticalReviewSlots", Int64.Type}, {"RequiredAlerts", Int64.Type}, {"ExcessAlerts", Int64.Type}, {"CapacitySufficient", type logical}, {"OperationalApproval", type logical}, {"Note", type text}}, "en-US")
in
    Typed
