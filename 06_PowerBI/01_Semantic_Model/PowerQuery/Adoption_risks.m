let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_adoption_risks.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Risk", type text}, {"ProposedResponsibleRole", type text}, {"RequiredEvidence", type text}, {"Status", type text}, {"ActualOwnerApproval", type logical}}, "en-US")
in
    Typed
