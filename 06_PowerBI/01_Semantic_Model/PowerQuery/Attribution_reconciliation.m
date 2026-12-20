let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_attribution_reconciliation.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Reference", type text}, {"N", Int64.Type}, {"Coalitions", Int64.Type}, {"ReferenceStandardized", type text}, {"ReferenceLogit", type number}, {"ReferenceProbability", type number}, {"MaxProbabilityAdditivityError", type number}, {"MaxLogitAdditivityError", type number}}, "en-US")
in
    Typed
