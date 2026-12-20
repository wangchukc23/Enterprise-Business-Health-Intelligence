let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_operational_gates.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Gate", type text}, {"Established", type logical}, {"RequiredForOperationalUse", type logical}, {"Status", type text}, {"Evidence", type text}, {"RequiredAction", type text}, {"OperationalApproval", type logical}}, "en-US")
in
    Typed
