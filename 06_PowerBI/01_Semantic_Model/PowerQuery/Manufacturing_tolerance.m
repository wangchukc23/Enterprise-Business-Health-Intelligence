let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_manufacturing_tolerance.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Policy", type text}, {"N", Int64.Type}, {"IllustrativeToleranceDays", Int64.Type}, {"WithinTolerance", Int64.Type}, {"OutsideUnder", Int64.Type}, {"OutsideOver", Int64.Type}, {"WithinRate", type number}, {"OperationalApproval", type logical}}, "en-US")
in
    Typed
